"""Bluesky public search: how often people talk about a trend, in what tone, and whether they want to buy.

The API returns at most 100 posts per call, newest first, so volume is measured as a rate: the number of
matching posts divided by the time they span. Every point ends at 00:00 UTC, so time-of-day bias is constant.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime

from app import catalog, db
from app.connectors.base import Doc, Http, Progress, Result, SourceError, store_docs
from app.text import FATIGUE, INTENT, alias_pattern, sentiment

API = "https://api.bsky.app/xrpc/app.bsky.feed.searchPosts"
BACKFILL_STEP, BACKFILL_POINTS = 14, 26
EVIDENCE = 6


def sample(http: Http, query: str, until: date) -> list[dict]:
    q = f'"{query}"' if " " in query or "-" in query else query
    r = http.get(API, {"q": q, "limit": 100, "sort": "latest", "until": f"{until.isoformat()}T00:00:00Z"})
    return r.json().get("posts", [])


def _when(p: dict) -> datetime:
    return datetime.fromisoformat(p["indexedAt"].replace("Z", "+00:00"))


def measure(posts: list[dict], pattern, until: date) -> dict[str, float] | None:
    """Rate, purchase intent, fatigue and tone of a sample. None when the sample is empty."""
    ok = [p for p in posts if pattern.search(p["record"].get("text", ""))]
    if not ok:
        return None
    end = datetime(until.year, until.month, until.day, tzinfo=UTC)
    span = max((end - min(_when(p) for p in posts)).total_seconds() / 86400, 1 / 24)
    # Fewer than 100 results means the whole history matched: cap the window at 90 days.
    if len(posts) < 90:
        span = min(span, 90.0)
        ok = [p for p in ok if (end - _when(p)).days < 90]
        if not ok:
            return None
    texts = [p["record"]["text"] for p in ok]
    out = {
        "bsky_rate": len(ok) / span,
        "bsky_sample": float(len(ok)),
        "bsky_intent": sum(bool(INTENT.search(t)) for t in texts) / len(ok),
        "bsky_fatigue": sum(bool(FATIGUE.search(t)) for t in texts) / len(ok),
    }
    en = [p["record"]["text"] for p in ok if "en" in (p["record"].get("langs") or [])]
    if len(en) >= 10:
        out["bsky_tone"] = sum(map(sentiment, en)) / len(en)
    return out


def evidence(trend: dict, posts: list[dict], pattern) -> list[Doc]:
    ok = [p for p in posts if pattern.search(p["record"].get("text", "")) and len(p["record"]["text"]) > 50]
    # Skip accounts that ask apps not to show their posts to logged-out readers.
    ok = [p for p in ok if not any(la.get("val") == "!no-unauthenticated" for la in p["author"].get("labels", []))]
    ok.sort(
        key=lambda p: (
            -(p.get("likeCount", 0) + 2 * p.get("repostCount", 0) + 25 * bool(INTENT.search(p["record"]["text"])))
        )
    )
    return [
        Doc(
            "Bluesky", "social",
            f"https://bsky.app/profile/{p['author']['did']}/post/{p['uri'].rsplit('/', 1)[1]}",
            f"Post about {trend['name']}", p["record"]["text"], p["indexedAt"],
            (p["record"].get("langs") or ["en"])[0][:2], p.get("likeCount", 0) + p.get("repostCount", 0),
            {"intent": bool(INTENT.search(p["record"]["text"]))},
        )
        for p in ok[:EVIDENCE]
    ]  # fmt: skip


def run(http: Http, progress: Progress) -> Result:
    today = db.today()
    jobs = []
    for t in catalog.trends():
        have = {
            r["day"]
            for r in db.rows("SELECT day FROM observation WHERE entity=? AND metric='bsky_rate'", (f"trend:{t['id']}",))
        }
        pat = alias_pattern(t["aliases"])
        jobs.append((t, pat, today, True))
        if not have:
            jobs += [(t, pat, today - BACKFILL_STEP * i, False) for i in range(1, BACKFILL_POINTS + 1)]
    res, failed = Result(), 0

    def one(job):
        t, pat, day, live = job
        until = date.fromordinal(day)
        try:
            posts = sample(http, t["query"], until)
        except SourceError:
            return None
        return t, day, measure(posts, pat, until), evidence(t, posts, pat) if live else []

    with ThreadPoolExecutor(4) as pool:
        for n, out in enumerate(pool.map(one, jobs)):
            if out is None:
                failed += 1
                continue
            t, day, m, docs = out
            ent = f"trend:{t['id']}"
            m = m or {"bsky_rate": 0.0}
            res.added += db.observe((ent, k, "world", day, v, "bluesky") for k, v in m.items())
            r = store_docs("bluesky", docs)
            res.duplicates += r.duplicates
            if n % 25 == 0:
                progress(f"{n}/{len(jobs)}")
    if failed == len(jobs):
        raise SourceError("api.bsky.app refused every request")
    res.message = f"{len(jobs)} samples" + (f", {failed} failed" if failed else "")
    return res
