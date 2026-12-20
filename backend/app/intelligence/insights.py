"""Cross-trend reads: relations, brands, markets, opportunities. Everything is counted from collected documents
and series; an absence of evidence is always labelled as such."""

from __future__ import annotations

import json
from functools import lru_cache

import numpy as np

from app import catalog, db
from app.intelligence import engine
from app.intelligence.series import change, fill, pct

RISING = ("weak", "emerging", "growing")
LANG_MARKET = {"en": "English", "fr": "French", "de": "German", "es": "Spanish", "it": "Italian", "ja": "Japanese"}  # fmt: skip


def stamp() -> str:
    r = db.one("SELECT (SELECT COUNT(*) FROM document) a, (SELECT MAX(updated_at) FROM kv WHERE key='analysis') b")
    return f"{db.settings.db_path}:{r['a']}:{r['b']}"


# ── relations ────────────────────────────────────────────────────────────────
def links() -> list[dict]:
    return _links(stamp())


@lru_cache(maxsize=1)
def _links(_: str) -> list[dict]:
    """Pairs named in the same article, with their lift: how much more often than chance.

    Round-ups naming more than eight subjects are skipped: they link everything to everything."""
    docs: dict[int, list[str]] = {}
    for r in db.rows(
        """SELECT m.doc_id, m.type, m.value FROM mention m JOIN document d ON d.id=m.doc_id
           WHERE m.type IN ('trend','brand') AND d.duplicate_of IS NULL AND d.kind IN ('press','report','import')"""
    ):
        docs.setdefault(r["doc_id"], []).append(f"{r['type']}:{r['value']}")
    n, single, pair, where = len(docs), {}, {}, {}
    for doc, ents in docs.items():
        ents = sorted(set(ents))
        for e in ents:
            single[e] = single.get(e, 0) + 1
        if 2 <= len(ents) <= 8:
            for i, a in enumerate(ents):
                for b in ents[i + 1 :]:
                    pair[(a, b)] = pair.get((a, b), 0) + 1
                    where.setdefault((a, b), []).append(doc)
    out = []
    for (a, b), c in pair.items():
        lift = c * n / (single[a] * single[b])
        if lift > 1.2 and (c >= 2 or not (a.startswith("brand") and b.startswith("brand"))):
            out.append({"a": a, "b": b, "count": c, "lift": round(lift, 1), "docs": where[(a, b)][:5]})
    return sorted(out, key=lambda x: (-x["count"], -x["lift"]))


def graph(limit: int = 260) -> dict:
    sc = engine.scores()
    names = {f"trend:{t['id']}": t for t in catalog.trends()} | {f"brand:{b['id']}": b for b in catalog.brands()}
    ls = [x for x in links() if x["a"] in names and x["b"] in names][:limit]
    deg: dict[str, int] = {}
    for x in ls:
        deg[x["a"]] = deg.get(x["a"], 0) + x["count"]
        deg[x["b"]] = deg.get(x["b"], 0) + x["count"]
    nodes = []
    for e, d in deg.items():
        kind, i = e.split(":", 1)
        s = sc.get(i, {}) if kind == "trend" else {}
        nodes.append({"id": e, "kind": kind, "key": i, "name": names[e]["name"], "name_fr": names[e].get("name_fr", names[e]["name"]),
                      "sector": names[e]["sector"], "degree": d, "stage": s.get("stage"), "popularity": s.get("popularity")})  # fmt: skip
    return {"nodes": nodes, "links": ls}


# ── brands ───────────────────────────────────────────────────────────────────
def brands() -> list[dict]:
    return _brands(stamp())


@lru_cache(maxsize=1)
def _brands(_: str) -> list[dict]:
    """Brand exposure to rising trends, and rising trends of their sector they are not seen with."""
    sc = engine.scores()
    wk, _end = engine.recent("brand:")
    press = {r["v"]: r for r in db.rows(
        """SELECT m.value v, COUNT(*) n, COUNT(DISTINCT d.publisher) pubs FROM mention m JOIN document d ON d.id=m.doc_id
           WHERE m.type='brand' AND d.duplicate_of IS NULL AND d.published_at >= date('now','-90 day') GROUP BY m.value""")}  # fmt: skip
    co: dict[str, dict[str, int]] = {}
    for x in links():
        for a, b in ((x["a"], x["b"]), (x["b"], x["a"])):
            if a.startswith("brand:") and b.startswith("trend:"):
                co.setdefault(a[6:], {})[b[6:]] = x["count"]
    seen_with: dict[str, int] = {}
    for m in co.values():
        for t in m:
            seen_with[t] = seen_with.get(t, 0) + 1
    out = []
    for b in catalog.brands():
        w = fill(engine.total(wk.get(b["id"], {})))
        mine = co.get(b["id"], {})
        linked = sorted(((t, c) for t, c in mine.items() if t in sc), key=lambda x: -x[1])
        rising = [t for t, _ in linked if sc[t]["stage"] in RISING]
        # A gap needs proof that brands do talk about the trend: at least one other brand is already seen with it.
        gaps = [
            t
            for t, s in sc.items()
            if s["sector"] == b["sector"]
            and s["stage"] in ("emerging", "growing")
            and t not in mine
            and seen_with.get(t, 0) >= 1
        ]
        gaps.sort(key=lambda t: -(sc[t]["velocity"] or 0))
        p = press.get(b["id"], {"n": 0, "pubs": 0})
        n = p["n"]
        out.append({
            "id": b["id"], "name": b["name"], "sector": b["sector"], "articles": n, "publishers": p["pubs"],
            "views": round(float(w[-4:].mean())) if len(w) >= 4 else None,
            "g13": None if len(w) < 26 else round(pct(change(w, 13, 13)), 1),
            "yoy": None if len(w) < 65 else round(pct(change(w, 13, 13, gap=39)), 1),
            "spark": [round(float(x)) for x in w[-52:]],
            "trends": [{"id": t, "count": c, "stage": sc[t]["stage"]} for t, c in linked[:12]],
            "rising": len(rising), "gaps": gaps[:5],
            # Under 8 articles, a missing association says nothing about the brand.
            "gap_reliable": n >= 8,
        })  # fmt: skip
    return sorted(out, key=lambda x: (-x["articles"], -(x["views"] or 0)))


# ── opportunities ────────────────────────────────────────────────────────────
def opportunities() -> list[dict]:
    """Demand signals set against the supply we can observe. The score is the product of what it shows, so a
    trend with a strong rise but a saturated offer cannot rank first."""
    sc = engine.scores()
    crowd: dict[str, int] = {}
    for b in brands():
        for t in b["trends"]:
            crowd[t["id"]] = crowd.get(t["id"], 0) + 1
    supply = {
        r["t"]: r
        for r in db.rows(
            "SELECT trend_id t, COUNT(*) n, COUNT(DISTINCT NULLIF(lower(brand),'')) b FROM product GROUP BY trend_id"
        )
    }
    out = []
    for t, s in sc.items():
        if s["stage"] not in RISING or s["velocity"] is None:
            continue
        demand = (s["velocity"] - 50) / 50
        talk = s["talk"]["growth"] if s["talk"] else None
        if demand <= 0.05:
            continue
        sup = supply.get(t)
        n_prod = sup["n"] if sup else None
        listing = next((c for c in s["commerce"] if c["id"] == "listings"), None)
        # 1 = little supply observed, 0 = crowded. Unknown supply gets a neutral 0.5 and says so.
        room = 0.5 if n_prod is None else float(1 / (1 + (n_prod / 150) ** 0.8))
        brand_room = 1 / (1 + crowd.get(t, 0) / 4)
        trust = s["confidence"] / 100
        score = (
            100
            * (0.45 * demand + 0.25 * room + 0.15 * brand_room + 0.15 * min((s["voice"]["intent"] or 0) / 15, 1))
            * (0.5 + 0.5 * trust)
        )
        if n_prod is None:
            score *= 0.75  # nothing known about supply: a lead to verify ranks under a measured one
        kind = (
            "white_space"
            if n_prod is not None and room > 0.5
            else "ride"
            if s["market"] == "translating"
            else "crowded"
            if n_prod is not None and room < 0.25
            else "explore"
        )
        out.append({"id": t, "score": round(score), "kind": kind, "demand": s["velocity"], "talk_growth": talk, "products": n_prod,
                    "product_brands": sup["b"] if sup else None, "listing_growth": listing["growth"] if listing else None,
                    "brands_seen": crowd.get(t, 0), "intent": s["voice"]["intent"], "confidence": s["confidence"], "market": s["market"], "stage": s["stage"]})  # fmt: skip
    return sorted(out, key=lambda x: -x["score"])


# ── markets ──────────────────────────────────────────────────────────────────
def languages() -> list[dict]:
    """For each language edition: which trends over-index there, and which one moved first."""
    wk, end = engine.recent()
    if not wk:
        return []
    level = {g: {} for g in LANG_MARKET}
    growth: dict[str, dict[str, float]] = {g: {} for g in LANG_MARKET}
    for t, gs in wk.items():
        if len(gs) < 3:  # an article that exists in one language only would over-index there by construction
            continue
        for g, w in gs.items():
            f = fill(w)
            if len(f) >= 26 and f[-13:].mean() >= 70:
                level[g][t] = float(f[-4:].mean())
                growth[g][t] = pct(change(f, 13, 13))
    share_all: dict[str, float] = {}
    for g in level:
        tot = sum(level[g].values()) or 1
        for t, v in level[g].items():
            share_all[t] = share_all.get(t, 0) + v / tot / len(level)
    out = []
    for g, lv in level.items():
        tot = sum(lv.values()) or 1
        over = sorted(
            ((t, (v / tot) / max(share_all[t], 1e-9)) for t, v in lv.items() if v >= 200), key=lambda x: -x[1]
        )
        med = float(np.median(list(growth[g].values()))) if growth[g] else 0
        fast = sorted(((t, v) for t, v in growth[g].items()), key=lambda x: -x[1])
        out.append({"lang": g, "name": LANG_MARKET[g], "trends": len(lv), "median_g13": round(med, 1),
                    "over": [{"id": t, "index": round(x * 100)} for t, x in over[:6]],
                    "fast": [{"id": t, "g13": round(x, 1)} for t, x in fast[:6]]})  # fmt: skip
    return out


def stats(dataset: str = "eurostat") -> list[dict]:
    return db.rows(
        "SELECT indicator, label, sector, geo, age, year, value, unit FROM stat WHERE dataset=? ORDER BY indicator, geo, age, year",
        (dataset,),
    )


def sector_context(sector: str | None, geo: str = "EU27_2020") -> list[dict]:
    """Official purchase data for a sector: latest year, 16-24 (or under 25) against everyone."""
    out = []
    for ds, g, young in (("eurostat", geo, "16-24"), ("bls", "US", "<25")):
        rs = db.rows(
            "SELECT * FROM stat WHERE dataset=? AND (sector=? OR ? IS NULL) AND geo=? ORDER BY indicator, year",
            (ds, sector, sector, g),
        )
        for ind in dict.fromkeys(r["indicator"] for r in rs):
            y = [r for r in rs if r["indicator"] == ind and r["age"] == young]
            a = {r["year"]: r["value"] for r in rs if r["indicator"] == ind and r["age"] == "all"}
            if y:
                first = next((r for r in y if r["year"] >= y[-1]["year"] - 5), y[0])
                out.append({"dataset": ds, "indicator": ind, "label": y[-1]["label"], "geo": g, "year": y[-1]["year"], "young": y[-1]["value"],
                            "all": a.get(y[-1]["year"]), "from_year": first["year"], "from": first["value"], "unit": y[-1]["unit"],
                            "series": [[r["year"], r["value"]] for r in y]})  # fmt: skip
    return out


# ── documents ────────────────────────────────────────────────────────────────
def documents(trend_id: str, kinds: tuple[str, ...] = ("press", "report", "import"), limit: int = 12) -> list[dict]:
    """Articles about a trend: title mentions first, then density of mentions, then recency."""
    rs = db.rows(
        f"""SELECT d.id, d.publisher, d.kind, d.url, d.title, substr(d.text,1,320) excerpt, d.published_at, d.engagement, d.meta, m.count
            FROM mention m JOIN document d ON d.id=m.doc_id
            WHERE m.type='trend' AND m.value=? AND d.duplicate_of IS NULL AND d.kind IN ({",".join("?" * len(kinds))})
            ORDER BY d.published_at DESC LIMIT 80""",  # noqa: S608
        (trend_id, *kinds),
    )
    from app.text import alias_pattern

    t = next((x for x in catalog.trends() if x["id"] == trend_id), None)
    pat = alias_pattern(t["aliases"]) if t else None
    for r in rs:
        r["meta"] = json.loads(r["meta"])
        r["central"] = bool(pat and pat.search(r["title"]))
    rs.sort(
        key=lambda r: (r["central"], min(r["count"], 4), r["engagement"] or 0, r["published_at"] or ""), reverse=True
    )
    return rs[:limit]


def products(trend_id: str, limit: int = 12) -> dict:
    latest = db.rows(
        "SELECT name, brand, url, day, countries FROM product WHERE trend_id=? AND brand<>'' ORDER BY day DESC LIMIT ?",
        (trend_id, limit),
    )
    for p in latest:
        p["date"], p["countries"] = db.iso(p.pop("day")), json.loads(p["countries"])
    top = db.rows(
        "SELECT MIN(brand) brand, COUNT(*) n FROM product WHERE trend_id=? AND brand<>'' GROUP BY lower(brand) ORDER BY n DESC LIMIT 8",
        (trend_id,),
    )
    geo: dict[str, int] = {}
    for r in db.rows("SELECT countries FROM product WHERE trend_id=?", (trend_id,)):
        for c in json.loads(r["countries"]):
            geo[c] = geo.get(c, 0) + 1
    return {"latest": latest, "brands": top, "countries": sorted(geo.items(), key=lambda x: -x[1])[:8],
            "total": db.one("SELECT COUNT(*) n FROM product WHERE trend_id=?", (trend_id,))["n"]}  # fmt: skip
