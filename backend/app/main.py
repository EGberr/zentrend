"""Zentrend HTTP API and static interface, in one local process. Run: `uv run uvicorn app.main:app --port 8477`."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import signal
import threading
import time
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field, field_validator
from sse_starlette.sse import EventSourceResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app import catalog, db
from app.catalog.categories import CATEGORIES, OF_TREND
from app.config import settings
from app.connectors import CONNECTORS, SourceError, discovery, imports
from app.intelligence import alerts, categories, engine, insights, now, validation
from app.jobs import refresh_analysis, worker
from app.rag import analyst
from app.rag.index import search

log = logging.getLogger("zentrend.api")
MAX_UPLOAD = 25 * 1024 * 1024
STARTED = time.time()


def _follow_parent(pid: int) -> None:
    while os.getppid() == pid:
        time.sleep(2)
    os.kill(os.getpid(), signal.SIGTERM)


def _warm() -> None:
    """Read the long history once at start, so that the first visit of a page does not wait for it. Collection starts
    afterwards: both at once made the first page three times slower."""
    try:
        categories.cards()
        insights.brands()
        insights.languages()
    except Exception:  # a page that needs them will report it
        log.exception("warm-up failed")
    finally:
        worker.start()


@asynccontextmanager
async def lifespan(_: FastAPI):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    db.init()
    catalog.seed()
    if (db.kv_get("analysis") or {}).get("version") != engine.VERSION and db.one("SELECT 1 FROM observation LIMIT 1"):
        await asyncio.to_thread(engine.refresh)
    if settings.exit_with_parent:
        threading.Thread(target=_follow_parent, args=(os.getppid(),), daemon=True).start()
    if settings.scheduler:
        threading.Thread(target=_warm, daemon=True).start()
    yield
    worker.stop()


app = FastAPI(title="Zentrend", version="2.0.0", lifespan=lifespan)
app.add_middleware(GZipMiddleware, minimum_size=2000)
# Local app: refuse other host names (DNS rebinding) and cross-site writes (a web page calling localhost).
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])


@app.middleware("http")
async def guard(request: Request, call_next):
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        origin = request.headers.get("origin")
        if origin and origin.split("://")[-1].split(":")[0] not in ("127.0.0.1", "localhost"):
            return JSONResponse({"detail": "cross-site request refused"}, status_code=403)
    t0 = time.perf_counter()
    response = await call_next(request)
    ms = (time.perf_counter() - t0) * 1000
    response.headers["Server-Timing"] = f"app;dur={ms:.1f}"
    response.headers["X-Content-Type-Options"] = "nosniff"
    if request.url.path.startswith("/api") and ms > 800:
        log.info("slow %s %.0f ms", request.url.path, ms)
    return response


@app.exception_handler(Exception)
async def unexpected(_: Request, exc: Exception) -> JSONResponse:
    log.exception("unhandled error", exc_info=exc)
    return JSONResponse({"detail": "internal error, see the server log"}, status_code=500)


def need(tid: str) -> dict:
    s = engine.scores().get(tid)
    if s is None:
        raise HTTPException(404, "unknown trend")
    return s


# ── health ───────────────────────────────────────────────────────────────────
@app.get("/api/health")
def health() -> dict:
    n = db.one(
        "SELECT (SELECT COUNT(*) FROM observation) observations, (SELECT COUNT(*) FROM document WHERE duplicate_of IS NULL) documents, (SELECT COUNT(*) FROM document WHERE duplicate_of IS NOT NULL) duplicates, (SELECT COUNT(*) FROM chunk WHERE vector IS NOT NULL) vectors, (SELECT COUNT(*) FROM chunk) chunks"
    )
    return {"app": "zentrend", "version": app.version, "uptime_s": round(time.time() - STARTED), "analyst": settings.analyst_mode, "counts": n,
            "analysis": db.kv_get("analysis"), "worker": worker.state()}  # fmt: skip


# ── trends ───────────────────────────────────────────────────────────────────
@app.get("/api/overview")
def overview() -> dict:
    sc = list(engine.scores().values())
    watched = {r["trend_id"] for r in db.rows("SELECT DISTINCT trend_id FROM alert_rule WHERE trend_id IS NOT NULL")}
    for s in sc:
        s["watched"] = s["id"] in watched
        s["category"] = OF_TREND.get(s["id"])
    return {
        "sectors": [{"id": k, "en": v[0], "fr": v[1]} for k, v in catalog.SECTORS.items()],
        "categories": categories.cards(),
        "shops": categories.shops(),
        "trends": sc,
        "analysis": db.kv_get("analysis"),
        "unseen": db.one("SELECT COUNT(*) n FROM alert_event WHERE seen=0")["n"],
        "health": health(),
    }


@app.get("/api/trends/{tid}")
def trend(tid: str) -> dict:
    s = need(tid)
    t = next(x for x in catalog.trends() if x["id"] == tid)
    rel = [x for x in insights.links() if f"trend:{tid}" in (x["a"], x["b"])]
    names = {f"brand:{b['id']}": b["name"] for b in catalog.brands()} | {
        f"trend:{k}": v["name"] for k, v in engine.scores().items()
    }
    related = []
    for x in rel[:30]:
        o = x["b"] if x["a"] == f"trend:{tid}" else x["a"]
        kind, key = o.split(":", 1)
        if o in names:
            related.append({"kind": kind, "id": key, "name": names[o], "count": x["count"], "lift": x["lift"]})
    history = db.rows("SELECT day, stage FROM score WHERE trend_id=? ORDER BY day", (tid,))
    opp = next((o for o in insights.opportunities() if o["id"] == tid), None)
    return {**s, "description": t["description"], "description_fr": t["description_fr"], "aliases": t["aliases"], "wiki": {k: v for k, v in t["wiki"].items() if len(k) == 2},
            **engine.curve(tid), "related": related, "documents": insights.documents(tid), "posts": insights.documents(tid, ("social",), 6),
            "products": insights.products(tid), "official": insights.sector_context(s["sector"]), "opportunity": opp,
            "verdicts": [{"date": db.iso(h["day"]), "stage": h["stage"]} for h in history],
            "now": now.about(f"trend:{tid}"), "brief": db.kv_get(f"brief:{tid}")}  # fmt: skip


@app.get("/api/categories/{cid}")
def category(cid: str) -> dict:
    if cid not in CATEGORIES:
        raise HTTPException(404, "unknown category")
    return categories.detail(cid)


@app.get("/api/compare")
def compare(ids: str = Query(max_length=200)) -> dict:
    chosen = [i for i in dict.fromkeys(ids.split(",")) if i][:5]
    return {
        "items": [
            {**need(i), **{k: v for k, v in engine.curve(i).items() if k in ("weeks", "values", "signals")}}
            for i in chosen
        ]
    }


@app.get("/api/discoveries")
def discoveries() -> dict:
    d = db.kv_get("discoveries") or {"items": []}
    tracked = {t["id"] for t in catalog.trends()}
    for i in d["items"]:
        i["tracked"] = i["id"] in tracked
    return {**d, "google": db.kv_get("google_trending")}


@app.post("/api/discoveries/{cid}/track")
def track(cid: str) -> dict:
    try:
        tid = discovery.adopt(cid)
    except KeyError:
        raise HTTPException(404, "unknown subject") from None
    worker.enqueue(["wikimedia", "bluesky"])
    return {"id": tid, "queued": True}


# ── market reads ─────────────────────────────────────────────────────────────
@app.get("/api/graph")
def graph() -> dict:
    return insights.graph()


@app.get("/api/brands")
def brands() -> dict:
    return {"brands": insights.brands()}


@app.get("/api/opportunities")
def opportunities() -> dict:
    return {"items": insights.opportunities()}


@app.get("/api/markets")
def markets() -> dict:
    return {"languages": insights.languages(), "eurostat": insights.stats("eurostat"), "bls": insights.stats("bls")}


@app.get("/api/validation")
def validate() -> dict:
    v = db.kv_get("validation")
    a = db.kv_get("analysis") or {}
    if v is None or v["at"][:10] < a.get("at", "")[:10]:
        v = validation.replay()
    return v or {}


@app.get("/api/search")
def search_api(
    q: str = Query(min_length=2, max_length=200),
    k: int = Query(10, ge=1, le=30),
    mode: Literal["lexical", "dense", "hybrid", "hybrid_rerank"] = "hybrid_rerank",
) -> dict:
    t0 = time.perf_counter()
    hits = [h.to_dict() for h in search(q, k=k, mode=mode)]
    return {"hits": hits, "ms": round((time.perf_counter() - t0) * 1000, 1)}


# ── analyst ──────────────────────────────────────────────────────────────────
class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=8000)


class Ask(BaseModel):
    question: str = Field(min_length=3, max_length=600)
    lang: Literal["fr", "en"] = "fr"
    trend: str | None = None
    category: str | None = None
    history: list[Turn] = Field(default_factory=list, max_length=12)


def sse(gen):
    async def stream():
        try:
            async for e in gen:
                yield {"data": json.dumps(e, ensure_ascii=False)}
        except Exception:
            log.exception("answer failed")
            yield {"data": json.dumps({"type": "error"})}

    return EventSourceResponse(stream())


@app.post("/api/ask")
async def ask(body: Ask):
    return sse(
        analyst.answer(body.question, body.lang, [t.model_dump() for t in body.history], body.trend, body.category)
    )


@app.post("/api/trends/{tid}/brief")
async def brief(tid: str, lang: Literal["fr", "en"] = "fr"):
    """AI reading of one trend, stored so that it is written once per data refresh."""
    s = need(tid)
    q = (f"Analyse la tendance « {s['name_fr']} » : où en est-elle, qu'est-ce qui la porte, que dit le signal commercial, et quelles perspectives pour une marque ?" if lang == "fr"
         else f"Analyse the trend “{s['name']}”: where does it stand, what drives it, what does the commercial signal say, and what is the outlook for a brand?")  # fmt: skip

    async def gen():
        text, saved = "", {}
        async for e in analyst.answer(q, lang, trend=tid):
            if e["type"] == "text":
                text += e["delta"]
            elif e["type"] == "reset":
                text = ""
            elif e["type"] == "evidence":
                saved["evidence"] = e["items"]
            elif e["type"] == "verification":
                saved["verification"] = e
            elif e["type"] == "done":
                db.kv_set(
                    f"brief:{tid}",
                    {**saved, "text": text, "lang": lang, "mode": e["mode"], "model": e["model"], "at": db.now()},
                )
            yield e

    return sse(gen())


# ── alerts ───────────────────────────────────────────────────────────────────
class Rule(BaseModel):
    trend_id: str | None = None
    sector: str | None = None
    metric: str
    op: Literal[">=", "<=", "="]
    threshold: str = Field(max_length=20)

    @field_validator("metric")
    @classmethod
    def known(cls, v: str) -> str:
        if v not in alerts.METRICS:
            raise ValueError("unknown metric")
        return v


@app.get("/api/alerts")
def list_alerts() -> dict:
    ev = db.rows("SELECT * FROM alert_event ORDER BY id DESC LIMIT 100")
    for e in ev:
        e["detail"] = json.loads(e["detail"])
    return {"rules": db.rows("SELECT * FROM alert_rule ORDER BY id DESC"), "events": ev}


@app.post("/api/alerts")
def add_rule(r: Rule) -> dict:
    if r.trend_id:
        need(r.trend_id)
    if r.sector and r.sector not in catalog.SECTORS:
        raise HTTPException(422, "unknown sector")
    if r.metric not in ("stage", "market"):
        try:
            float(r.threshold)
        except ValueError:
            raise HTTPException(422, "the threshold must be a number") from None
        if r.op == "=":
            raise HTTPException(422, "use >= or <= with a number")
    elif r.op != "=":
        raise HTTPException(422, "use = with a stage")
    with db.tx() as con:
        rid = con.execute(
            "INSERT INTO alert_rule(trend_id,sector,metric,op,threshold,created_at) VALUES(?,?,?,?,?,?)",
            (r.trend_id, r.sector, r.metric, r.op, r.threshold, db.now()),
        ).lastrowid
    return {"id": rid, "fired": alerts.evaluate()}


@app.delete("/api/alerts/{rid}")
def delete_rule(rid: int) -> dict:
    with db.tx() as con:
        con.execute("DELETE FROM alert_event WHERE rule_id=?", (rid,))
        n = con.execute("DELETE FROM alert_rule WHERE id=?", (rid,)).rowcount
    if not n:
        raise HTTPException(404, "unknown rule")
    return {"ok": True}


@app.post("/api/alerts/seen")
def seen() -> dict:
    with db.tx() as con:
        con.execute("UPDATE alert_event SET seen=1")
    return {"ok": True}


# ── sources ──────────────────────────────────────────────────────────────────
@app.get("/api/sources")
def sources() -> dict:
    last = {r["source"]: r for r in db.rows("SELECT * FROM run WHERE id IN (SELECT MAX(id) FROM run GROUP BY source)")}
    ok = {
        r["source"]: r["t"]
        for r in db.rows("SELECT source, MAX(finished_at) t FROM run WHERE status='ok' GROUP BY source")
    }
    pubs = db.rows(
        "SELECT publisher, kind, COUNT(*) n, MAX(published_at) latest FROM document WHERE source IN ('feeds','import') AND duplicate_of IS NULL GROUP BY publisher ORDER BY n DESC"
    )
    out = []
    for c in CONNECTORS.values():
        d = {
            k: getattr(c, k)
            for k in (
                "id",
                "name",
                "family",
                "role",
                "role_fr",
                "access",
                "access_fr",
                "limits",
                "limits_fr",
                "url",
                "every_hours",
                "blocked",
                "blocked_fr",
                "status",
            )
        }
        d["needs"] = [f"ZENTREND_{n.upper()}" for n in c.needs]
        out.append({**d, "last": last.get(c.id), "last_ok": ok.get(c.id)})
    return {"sources": out, "publishers": pubs, "worker": worker.state(), "health": health()}


@app.post("/api/sources/{sid}/run")
def run_source(sid: str) -> dict:
    ids = [c.id for c in CONNECTORS.values() if c.status == "ready"] if sid == "all" else [sid]
    if sid != "all" and (sid not in CONNECTORS or CONNECTORS[sid].status != "ready"):
        raise HTTPException(409, "this source cannot run automatically")
    return {"queued": worker.enqueue(ids)}


async def _read(file: UploadFile) -> bytes:
    raw = await file.read(MAX_UPLOAD + 1)
    if len(raw) > MAX_UPLOAD:
        raise HTTPException(413, "files are limited to 25 MB")
    return raw


@app.post("/api/import/series")
async def import_series(file: UploadFile = File(), source: str = Form()) -> dict:
    raw = await _read(file)
    try:
        r = await asyncio.to_thread(imports.import_series, raw, source)
    except SourceError as exc:
        raise HTTPException(422, str(exc)) from None
    await asyncio.to_thread(engine.refresh)
    return r.__dict__


@app.post("/api/import/document")
async def import_document(file: UploadFile = File(), publisher: str = Form("", max_length=80)) -> dict:
    raw = await _read(file)
    try:
        r = await asyncio.to_thread(imports.import_document, raw, file.filename or "study.txt", publisher)
    except SourceError as exc:
        raise HTTPException(422, str(exc)) from None
    await asyncio.to_thread(refresh_analysis)
    return r.__dict__


# ── interface ────────────────────────────────────────────────────────────────
@app.get("/{path:path}", include_in_schema=False)
def spa(path: str):
    if path.startswith("api/"):
        raise HTTPException(404, "unknown endpoint")
    root = settings.web_dir.resolve()
    f = (root / path).resolve()
    if f.is_relative_to(root) and f.is_file():
        cache = "public, max-age=31536000, immutable" if path.startswith("assets/") else "no-cache"
        return FileResponse(f, headers={"Cache-Control": cache})
    index = root / "index.html"
    if not index.exists():
        raise HTTPException(503, "interface not built: run `make build`")
    return FileResponse(index, headers={"Cache-Control": "no-cache"})
