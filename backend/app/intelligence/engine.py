"""Turns raw observations into scored, classified trends. Recomputed after each collection, cached in `score`."""

from __future__ import annotations

import json
import logging
import threading
from functools import lru_cache

import numpy as np

from app import catalog, db
from app.intelligence import stages
from app.intelligence.series import change, fill, forecast, pct, smooth, weekly

log = logging.getLogger("zentrend.engine")
VERSION = 1
FAMILIES = ("curiosity", "conversation", "media", "commerce")


# ── loading ──────────────────────────────────────────────────────────────────
def load(metric: str, prefix: str = "trend:") -> dict[str, dict[str, tuple[np.ndarray, np.ndarray]]]:
    """{entity id: {geo: (days, values)}}"""
    out: dict[str, dict[str, list]] = {}
    for r in db.db().execute(
        "SELECT entity, geo, day, value FROM observation WHERE metric=? AND entity LIKE ? ORDER BY entity, geo, day",
        (metric, prefix + "%"),
    ):
        out.setdefault(r[0][len(prefix) :], {}).setdefault(r[1], []).append((r[2], r[3]))
    return {
        e: {g: (np.array([d for d, _ in p]), np.array([v for _, v in p], dtype=float)) for g, p in gs.items()}
        for e, gs in out.items()
    }


def last_day(metric: str) -> int | None:
    r = db.one("SELECT MAX(day) d FROM observation WHERE metric=?", (metric,))
    return r["d"] if r else None


def wiki_weekly(prefix: str = "trend:", end: int | None = None) -> tuple[dict[str, dict[str, np.ndarray]], int | None]:
    """Weekly views per language edition. `end` is the last day every edition is expected to have published."""
    end = end or last_day("wiki_views")
    if end is None:
        return {}, None
    audience = {g: fill(weekly(d, v, end)) for g, (d, v) in load("wiki_total", "basket:").get("wikipedia", {}).items()}
    breaks, out = db.kv_get("wiki_breaks", {}), {}
    for e, gs in load("wiki_views", prefix).items():
        since = breaks.get(prefix + e, 0)  # see wikimedia.renames: redirects and new articles
        kept = {g: (d[d >= since], v[d >= since]) if g == "en" else (d, v) for g, (d, v) in gs.items()}
        if any(len(d) for d, _ in kept.values()):
            out[e] = {g: correct(weekly(d, v, end), audience.get(g)) for g, (d, v) in kept.items() if len(d)}
    return out, end


_reading = threading.Lock()


@lru_cache(maxsize=4)
def _recent(_path: str, prefix: str) -> tuple[dict[str, dict[str, np.ndarray]], int | None]:
    return wiki_weekly(prefix)


def recent(prefix: str = "trend:") -> tuple[dict[str, dict[str, np.ndarray]], int | None]:
    """`wiki_weekly` for the pages: reading millions of daily rows takes seconds, and they change once per collection."""
    with _reading:  # otherwise two first visits at once each read them all
        return _recent(str(db.settings.db_path), prefix)


def correct(w: np.ndarray, audience: np.ndarray | None) -> np.ndarray:
    """Express past weeks at today's Wikipedia audience.

    Wikipedia itself loses readers (about 20% in a year for most editions, November 2026 against November 2025).
    Uncorrected, almost every subject would look like it is dying. The 13-week mean keeps weekly noise out."""
    if audience is None or len(audience) < 13 or not len(w):
        return w
    level = smooth(audience, 13)
    ratio = level[-1] / np.maximum(level, 1)
    n = len(w)
    ratio = ratio[-n:] if len(ratio) >= n else np.concatenate([np.full(n - len(ratio), ratio[0]), ratio])
    return w * ratio


def total(by_geo: dict[str, np.ndarray]) -> np.ndarray:
    """Sum of editions, aligned on the last week. Missing weeks before an article existed count as zero."""
    n = max((len(w) for w in by_geo.values()), default=0)
    out = np.zeros(n)
    for w in by_geo.values():
        f = fill(w)
        if len(f):
            out[n - len(f) :] += f
    nz = np.flatnonzero(out > 0)
    return out[nz[0] :] if len(nz) else out[:0]


def rank_pct(values: dict[str, float]) -> dict[str, float]:
    ids = list(values)
    if not ids:
        return {}
    v = np.array([values[i] for i in ids])
    order = v.argsort().argsort()
    return {i: float(100 * o / max(len(ids) - 1, 1)) for i, o in zip(ids, order, strict=True)}


# ── per-family signals ───────────────────────────────────────────────────────
def conversation(points: tuple[np.ndarray, np.ndarray] | None) -> dict | None:
    """Bluesky rate: median of recent samples against the previous ones."""
    if points is None or len(points[0]) == 0:
        return None
    d, v = points
    end = d.max()
    recent, prior = v[d > end - 45], v[(d <= end - 45) & (d > end - 180)]
    year = v[(d <= end - 300) & (d > end - 400)]
    g = (
        float(np.log((np.median(recent) + 0.2) / (np.median(prior) + 0.2)))
        if len(recent) >= 3 and len(prior) >= 4
        else None
    )
    y = (
        float(np.log((np.median(recent) + 0.2) / (np.median(year) + 0.2)))
        if len(recent) >= 3 and len(year) >= 3
        else None
    )
    return {
        "level": float(np.median(recent)),
        "growth": g,
        "yoy": y,
        "points": [[int(a), round(float(b), 2)] for a, b in zip(d, v, strict=True)],
    }


def listings(points, basket: dict[int, float]) -> dict | None:
    """New products per month as a share of everything added to the database, last 6 full months vs the same 6 a year ago."""
    if points is None or not basket:
        return None
    d, v = points
    months = sorted(m for m in d.tolist() if m in basket)
    current = db.today() - 25  # the current month is incomplete, and contributors need time
    full = [m for m in months if m <= current][-18:]
    val = dict(zip(d.tolist(), v.tolist(), strict=True))
    n_recent, n_prior = sum(val[m] for m in full[-6:]), sum(val[m] for m in full[-18:-12])
    b_recent, b_prior = sum(basket[m] for m in full[-6:]), sum(basket[m] for m in full[-18:-12])
    growth = None
    if len(full) == 18 and n_recent >= 5 and n_prior >= 10 and b_recent and b_prior:
        growth = float(np.log(((n_recent + 1) / b_recent) / ((n_prior + 1) / b_prior)))
    return {"id": "listings", "growth": growth, "present": n_recent >= 5, "n": int(n_recent), "prior": int(n_prior),
            "points": [[m, val[m]] for m in months if m <= current]}  # fmt: skip


def app_chart(by_geo: dict | None) -> dict | None:
    if not by_geo:
        return None
    now = {g: float(v[-1]) for g, (_, v) in by_geo.items()}
    charted = {g: int(101 - v) for g, v in now.items() if v > 0}
    growth = None
    spans = [d.max() - d.min() for d, _ in by_geo.values()]
    if max(spans) >= 28:
        a = np.mean([v[d > d.max() - 7].mean() for d, v in by_geo.values()])
        b = np.mean([v[d <= d.max() - 21].mean() for d, v in by_geo.values() if (d <= d.max() - 21).any()] or [a])
        growth = float(np.log((a + 5) / (b + 5)))
    return {"id": "app_chart", "growth": growth, "present": bool(charted), "n": len(charted), "ranks": charted}


def imported(by_geo: dict | None, name: str) -> dict | None:
    """Sales or TikTok Shop files: last quarter of the file against the one before."""
    if not by_geo:
        return None
    d = np.concatenate([x[0] for x in by_geo.values()])
    v = np.concatenate([x[1] for x in by_geo.values()])
    end = d.max()
    a, b = v[d > end - 91], v[(d <= end - 91) & (d > end - 182)]
    g = float(np.log((a.mean() + 1) / (b.mean() + 1))) if len(a) >= 3 and len(b) >= 3 else None
    return {"id": name, "growth": g, "present": bool(v.sum() > 0), "n": int(len(v))}


def press() -> dict[str, dict]:
    """Articles and distinct publishers per trend over 30 and 90 days."""
    out: dict[str, dict] = {}
    for r in db.rows(
        """SELECT m.value t, SUM(d.published_at >= date('now','-30 day')) d30, COUNT(*) d90, COUNT(DISTINCT d.publisher) pubs
           FROM mention m JOIN document d ON d.id=m.doc_id
           WHERE m.type='trend' AND d.kind IN ('press','report','import') AND d.duplicate_of IS NULL AND d.published_at >= date('now','-90 day')
           GROUP BY m.value"""
    ):
        out[r["t"]] = {"d30": r["d30"], "d90": r["d90"], "publishers": r["pubs"]}
    return out


# ── scoring ──────────────────────────────────────────────────────────────────
def confidence(families: dict[str, bool], sh: dict | None, level_pct: float, agree: float | None, voice_n: int) -> dict:
    """How much the verdict can be trusted, with its parts so the interface can explain it."""
    parts = {
        "coverage": 35 * sum(families.values()) / len(FAMILIES),
        "history": 25 * min((sh or {}).get("weeks", 0) / 104, 1),
        "volume": 20 * min(level_pct / 50, 1) * 0.6 + 20 * min(voice_n / 100, 1) * 0.4,
        "agreement": 20 * (0.5 if agree is None else agree),
    }
    return {"score": round(sum(parts.values())), "parts": {k: round(v, 1) for k, v in parts.items()}}


def compute() -> list[dict]:
    trends = catalog.trends()
    wk, end = wiki_weekly()
    tot = {t["id"]: total(wk.get(t["id"], {})) for t in trends}
    shapes = {i: stages.shape(w) for i, w in tot.items()}
    # Under 20 views a day the curve is noise: the conversation is read instead.
    shapes = {i: None if s and s["level"] < 140 else s for i, s in shapes.items()}
    known = [s["g13_adj"] for s in shapes.values() if s and s["g13_adj"] is not None]
    drift = float(np.median(known)) if len(known) >= 20 else 0.0
    rate, tone, intent, fatigue, size = (
        load(m) for m in ("bsky_rate", "bsky_tone", "bsky_intent", "bsky_fatigue", "bsky_sample")
    )
    conv = {t["id"]: conversation(rate.get(t["id"], {}).get("world")) for t in trends}
    cknown = [c["growth"] for c in conv.values() if c and c["growth"] is not None]
    cdrift = float(np.median(cknown)) if len(cknown) >= 20 else 0.0
    lst, charts = load("listings"), load("app_chart")
    basket = {
        int(d): float(v)
        for d, v in zip(*load("listings", "basket:").get("off", {}).get("world", ([], [])), strict=True)
    }
    shop, sales = load("ttshop_units"), load("sales_units")
    gt, tk, yt = load("gt_interest"), load("tiktok_views"), load("yt_views")
    news = press()

    level = rank_pct({i: s["level"] for i, s in shapes.items() if s})
    talk = rank_pct({i: c["level"] for i, c in conv.items() if c})
    media = rank_pct({t["id"]: float(news.get(t["id"], {}).get("d90", 0)) for t in trends})

    def mean_of(table, tid: str, window: int = 60) -> float | None:
        p = table.get(tid, {}).get("world")
        if p is None:
            return None
        d, v = p
        w = v[d > d.max() - window]
        return float(w.mean()) if len(w) else None

    out = []
    for t in trends:
        tid, sh, c = t["id"], shapes[t["id"]], conv[t["id"]]
        stage, why = stages.lifecycle(sh, level.get(tid, 0), drift)
        cg = None if c is None or c["growth"] is None else c["growth"] - cdrift
        if sh is None and c and cg is not None:  # no encyclopaedia article: the conversation is the only curve
            stage = "weak" if cg > 0.25 else "unknown"  # one noisy source is never enough to call a trend emerging
            why = ["conversation_only"]

        commerce = [x for x in (listings(lst.get(tid, {}).get("world"), basket), app_chart(charts.get(tid)),
                                imported(shop.get(tid), "tiktok_shop"), imported(sales.get(tid), "sales")) if x]  # fmt: skip
        g13 = None if sh is None or sh["g13_adj"] is None else sh["g13_adj"] - drift
        attention = g13 if g13 is not None else cg
        mkt, mwhy = stages.market(attention, commerce, sh["yoy"] if sh else None)
        p = news.get(tid, {"d30": 0, "d90": 0, "publishers": 0})
        fams = {
            "curiosity": sh is not None,
            "conversation": c is not None and c["level"] >= 0.5,
            "media": p["d90"] >= 2,
            "commerce": bool(commerce),
        }

        dirs = [np.sign(x) for x in (g13, cg, *(k["growth"] for k in commerce)) if x is not None and abs(x) > 0.05]
        agree = None if len(dirs) < 2 else abs(sum(dirs)) / len(dirs)
        voice_n = int(size.get(tid, {}).get("world", (None, np.array([0.0])))[1][-1]) if tid in size else 0
        conf = confidence(fams, sh, level.get(tid, 0), agree, voice_n)

        # popularity: how present the subject is today among tracked trends, whatever its direction
        parts = [(level.get(tid), 0.5), (talk.get(tid) if c else None, 0.3), (media.get(tid), 0.2)]
        popularity = sum(v * w for v, w in parts if v is not None) / sum(w for v, w in parts if v is not None)
        # growth: 50 = moves with the others, one log unit (x2.7) saturates it
        moves = [(g13, 0.45), (sh["yoy"] if sh else None, 0.25), (None if cg is None else cg * 0.6, 0.30)]
        have = [(v, w) for v, w in moves if v is not None]
        velocity = (
            50 + 50 * float(np.tanh(sum(v * w for v, w in have) / sum(w for _, w in have) * 1.6)) if have else None
        )
        maturity = None
        if sh:
            age = min(sh["weeks"] / 208, 1) if not sh["from_zero"] else min(sh["half_width"] / 104, 1)
            flat = 1 - min(abs(g13 or 0) / 0.6, 1)
            maturity = round(100 * (0.4 * age + 0.35 * level.get(tid, 0) / 100 + 0.25 * flat))

        in_rate, fa_rate, to_rate = mean_of(intent, tid), mean_of(fatigue, tid), mean_of(tone, tid)
        commercial = max((k["growth"] for k in commerce if k["growth"] is not None), default=None)
        out.append({
            "id": tid, "name": t["name"], "name_fr": t["name_fr"], "sector": t["sector"], "image": t["image"], "origin": t["origin"],
            "stage": stage, "why": why, "market": mkt, "market_why": mwhy,
            "popularity": round(popularity), "velocity": None if velocity is None else round(velocity), "maturity": maturity,
            "confidence": conf["score"], "confidence_parts": conf["parts"], "families": fams, "agreement": agree,
            "curve": stages.describe(sh),
            "relative_g13": None if g13 is None else round(pct(g13), 1),
            "talk": None if c is None else {"rate": round(c["level"], 1), "growth": None if cg is None else round(pct(cg), 1),
                                            "yoy": None if c["yoy"] is None else round(pct(c["yoy"]), 1)},
            "voice": {"intent": None if in_rate is None else round(100 * in_rate, 1), "fatigue": None if fa_rate is None else round(100 * fa_rate, 1),
                      "tone": None if to_rate is None else round(to_rate, 2), "sample": voice_n},
            "press": p,
            "commerce": [{"id": k["id"], "growth": None if k["growth"] is None else round(pct(k["growth"]), 1), "present": k["present"], "n": k["n"],
                          **{x: k[x] for x in ("ranks", "prior") if x in k}} for k in commerce],
            "commerce_growth": None if commercial is None else round(pct(commercial), 1),
            "imports": [n for n, tb in (("google_trends", gt), ("tiktok", tk), ("youtube", yt)) if tid in tb],
            "spark": [round(float(x)) for x in tot[tid][-52:]],
            "asof": db.iso(end) if end else None,
        })  # fmt: skip
    return out


_lock = threading.Lock()


def refresh() -> list[dict]:
    """Recompute and store today's snapshot (one per day, so past verdicts stay auditable)."""
    with _lock:
        data = compute()
        day = db.today()
        with db.tx() as con:
            con.executemany(
                "INSERT OR REPLACE INTO score VALUES(?,?,?,?)",
                [(t["id"], day, t["stage"], json.dumps(t, ensure_ascii=False)) for t in data],
            )
        db.kv_set("analysis", {"at": db.now(), "version": VERSION})
        clear()
        return data


def clear() -> None:
    _recent.cache_clear()
    _all.cache_clear()
    curve.cache_clear()


@lru_cache(maxsize=1)
def _all(_path: str) -> dict[str, dict]:
    return {r["trend_id"]: json.loads(r["payload"]) for r in db.rows(
        "SELECT s.trend_id, s.payload FROM score s JOIN (SELECT trend_id, MAX(day) d FROM score GROUP BY trend_id) x ON x.trend_id=s.trend_id AND x.d=s.day")}  # fmt: skip


def scores() -> dict[str, dict]:
    return _all(str(db.settings.db_path))


@lru_cache(maxsize=256)
def curve(trend_id: str) -> dict:
    """Everything a trend page draws: weekly curve per edition, forecast, conversation, commerce, imports."""
    end = last_day("wiki_views")
    geos: dict[str, np.ndarray] = {}
    for r in db.rows(
        "SELECT DISTINCT geo FROM observation WHERE entity=? AND metric='wiki_views'", (f"trend:{trend_id}",)
    ):
        p = (
            db.db()
            .execute(
                "SELECT day, value FROM observation WHERE entity=? AND metric='wiki_views' AND geo=? ORDER BY day",
                (f"trend:{trend_id}", r["geo"]),
            )
            .fetchall()
        )
        geos[r["geo"]] = weekly(np.array([x[0] for x in p]), np.array([x[1] for x in p], dtype=float), end)
    tot = total(geos)
    n = len(tot)
    extra = {}
    for metric in (
        "bsky_rate",
        "listings",
        "gt_interest",
        "tiktok_views",
        "ttshop_units",
        "sales_units",
        "yt_views",
        "reddit_rate",
        "ebay_listings",
        "app_chart",
    ):
        rs = db.rows(
            "SELECT geo, day, value FROM observation WHERE entity=? AND metric=? ORDER BY geo, day",
            (f"trend:{trend_id}", metric),
        )
        if rs:
            g: dict[str, list] = {}
            for x in rs:
                g.setdefault(x["geo"], []).append([db.iso(x["day"]), round(x["value"], 2)])
            extra[metric] = g
    markets = {}
    for g, w in geos.items():
        f = fill(w)
        if len(f) >= 26:
            markets[g] = {"level": round(float(f[-4:].mean())), "g13": round(pct(change(f, 13, 13)) or 0, 1),
                          "yoy": None if len(f) < 65 else round(pct(change(f, 13, 13, gap=39)) or 0, 1), "spark": [round(float(x)) for x in f[-52:]]}  # fmt: skip
    return {
        "weeks": [db.iso(end - 7 * (n - 1 - i)) for i in range(n)] if end else [],
        "values": [round(float(x)) for x in tot],
        "forecast": forecast(tot),
        "markets": markets,
        "signals": extra,
    }
