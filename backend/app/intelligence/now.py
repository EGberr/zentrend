"""What is bought, searched, worn or played right now, per category.

Two layers, so that a page never freezes on the day it was written:
- a short list read in dated rankings, shown only while its exact words are in the collected source and for
  `FRESH` days after that source was published, or last rewritten when it is older;
- the charts of the day (Apple, most-read Wikipedia articles), refreshed by the collection.
"""

from __future__ import annotations

import re
from datetime import date
from functools import lru_cache
from pathlib import Path

from app import catalog, db
from app.catalog.categories import CATEGORIES

LIST = Path(__file__).resolve().parents[1] / "catalog" / "now.txt"
FRESH = 240  # days
LIVE = {"music": ("apple_charts", "music"), "books": ("apple_charts", "books"), "social-apps": ("apple_charts", "apps"), "ai-tools": ("apple_charts", "apps"),
        "shopping-apps": ("apple_charts", "apps"), "video-games": ("most_read", "video-games"), "video-streaming": ("most_read", "video-streaming")}  # fmt: skip
ENOUGH = 5  # names below which a chart of the day says too little to be shown
STALE_CHART = 10  # days without a collection before a chart of the day is hidden


def flat(t: str) -> str:
    return re.sub(r"\s+", " ", t)


def entries() -> list[dict]:
    keys = ("category", "name", "words", "who", "en", "fr", "link")
    return [
        dict(zip(keys, (x.strip() for x in line.split("|")), strict=True))
        for line in LIST.read_text().splitlines()
        if line.strip() and not line.startswith("#")
    ]


@lru_cache(maxsize=1)
def _lists(_key: tuple) -> dict[str, list[dict]]:
    known = {f"trend:{t['id']}" for t in catalog.trends()} | {f"brand:{b['id']}" for b in catalog.brands()}
    docs = [
        {**d, "text": flat(f"{d['title']} {d['text']}")}
        for d in db.rows(
            "WITH d AS (SELECT *, COALESCE(published_at, json_extract(meta,'$.updated'), fetched_at) pub, json_extract(meta,'$.updated') upd "
            "FROM document WHERE source='studies') SELECT id, title, text, publisher, url, CASE WHEN pub > date('now', ?) THEN pub ELSE upd END at "
            "FROM d WHERE pub > date('now', ?) OR upd > date('now', ?) ORDER BY at DESC",
            (f"-{FRESH} day",) * 3,
        )
    ]
    out: dict[str, list[dict]] = {}
    for e in entries():
        d = next((d for d in docs if flat(e["words"]) in d["text"]), None)
        if d and e["category"] in CATEGORIES:
            out.setdefault(e["category"], []).append(
                {"name": e["name"].split(" = ")[0], "name_fr": e["name"].split(" = ")[-1], **{k: e[k] for k in ("who", "en", "fr")}, "link": e["link"] if e["link"] in known else None,
                 "publisher": d["publisher"], "url": d["url"], "title": d["title"], "date": d["at"][:10], "doc": d["id"]}
            )  # fmt: skip
    return out


def _today() -> dict[str, list[dict]]:
    r = db.one("SELECT COUNT(*) n, MAX(id) m FROM document WHERE source='studies'")
    return _lists((str(db.settings.db_path), r["n"], r["m"], date.today().isoformat()))


def lists(cid: str) -> list[dict]:
    return _today().get(cid, [])


def about(ref: str) -> list[dict]:
    """The rankings that name one trend or brand, e.g. `trend:gta-6`."""
    return [x for xs in _today().values() for x in xs if x["link"] == ref]


def live(cid: str) -> dict | None:
    """The chart of the day of a category, France and the United States first."""
    if cid not in LIVE:
        return None
    key, part = LIVE[cid]
    kept = db.kv_get(key)
    if not kept or (date.today() - date.fromisoformat(kept["day"])).days > STALE_CHART:
        return None
    by = (kept.get("charts") or kept.get("lists") or {}).get(part) or {}
    order = [c for c in ("fr", "us", "gb", "de", "es", "it") if len(by.get(c) or ()) >= ENOUGH]
    if not order:
        return None
    return {"kind": part if key == "apple_charts" else "read", "day": kept["day"], "countries": {c: by[c][:8] for c in order}}  # fmt: skip


def clear() -> None:
    _lists.cache_clear()
