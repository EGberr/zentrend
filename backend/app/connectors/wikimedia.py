"""Wikimedia pageviews: the longest free, official, daily measure of public curiosity (CC0)."""

from __future__ import annotations

import json
import re
from datetime import date, timedelta
from urllib.parse import quote

from app import catalog, db
from app.connectors.base import Doc, Http, Progress, Result, SourceError, store_docs

EDITIONS = ("en", "fr", "de", "es", "it", "ja")
START = date(2023, 1, 1)
# Anonymous clients get about 10 requests a minute (measured: HTTP 429 with Retry-After on the 11th). The connector
# stays under it and spreads the work: at most BUDGET series per run, the most useful and the most outdated first.
# Wikimedia grants more to clients that identify themselves: see ZENTREND_USER_AGENT in the README.
BUDGET = 90
STALE_DAYS = {"main": 1, "other": 5}
API = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article"


def resolve(http: Http, table: str, items: list[dict]) -> None:
    """Find each article's other language editions and its description, 20 titles per request, once per item."""
    groups: dict[str, list[dict]] = {}
    for i in items:
        if i["wiki"] and "done" not in i["wiki"]:
            groups.setdefault("en" if "en" in i["wiki"] else next(k for k in i["wiki"] if len(k) == 2), []).append(i)
    for lang, todo in groups.items():
        for n in range(0, len(todo), 20):
            batch = todo[n : n + 20]
            params = {"action": "query", "format": "json", "redirects": 1, "titles": "|".join(i["wiki"][lang] for i in batch),
                      "prop": "langlinks|extracts", "lllimit": 500, "exintro": 1, "explaintext": 1, "exsentences": 3, "exlimit": 20}  # fmt: skip
            pages: dict[str, dict] = {}
            moved: dict[str, str] = {}
            cont: dict = {}
            while True:
                r = http.get(f"https://{lang}.wikipedia.org/w/api.php", {**params, **cont}).json()
                q = r.get("query", {})
                moved |= {m["from"]: m["to"] for k in ("normalized", "redirects") for m in q.get(k, [])}
                for pg in q.get("pages", {}).values():
                    e = pages.setdefault(pg["title"], {"langlinks": [], "extract": ""})
                    e["langlinks"] += pg.get("langlinks", [])
                    e["extract"] = e["extract"] or pg.get("extract", "")
                cont = r.get("continue", {})
                if not cont:
                    break
            for item in batch:
                title = item["wiki"][lang]
                for _ in range(3):
                    title = moved.get(title, title)
                _save(table, item, lang, pages.get(title, {"langlinks": [], "extract": ""}))


def _save(table: str, item: dict, lang: str, page: dict) -> None:
    wiki = dict(item["wiki"])
    extract = re.sub(r"\s*\([^)]*(?:listen|romanized|Japanese|Korean|Arabic|Hangul)[^)]*\)", "", page["extract"])
    if "fixed" not in wiki:
        wiki |= {ll["lang"]: ll["*"] for ll in page["langlinks"] if ll["lang"] in EDITIONS}
    wiki["done"] = "1"
    item["wiki"] = wiki
    with db.tx() as con:
        con.execute(f"UPDATE {table} SET wiki=? WHERE id=?", (json.dumps(wiki, ensure_ascii=False), item["id"]))  # noqa: S608
        if table == "trend" and extract:
            con.execute("UPDATE trend SET description=? WHERE id=?", (extract, item["id"]))
    if table == "trend" and extract:
        url = f"https://{lang}.wikipedia.org/wiki/{quote(wiki[lang].replace(' ', '_'))}"
        store_docs("wikimedia", [Doc("Wikipedia", "reference", url, f"{item['name']}: background", extract, lang=lang)])


def french(http: Http) -> None:
    """French introductions, for the French interface. Asked once per article."""
    todo = [t for t in catalog.trends() if t["wiki"].get("fr") and not t["description_fr"]]
    for n in range(0, len(todo), 20):
        batch = todo[n : n + 20]
        params = {"action": "query", "format": "json", "redirects": 1, "titles": "|".join(i["wiki"]["fr"] for i in batch),
                  "prop": "extracts", "exintro": 1, "explaintext": 1, "exsentences": 3, "exlimit": 20}  # fmt: skip
        q = http.get("https://fr.wikipedia.org/w/api.php", params).json().get("query", {})
        moved = {m["from"]: m["to"] for k in ("normalized", "redirects") for m in q.get(k, [])}
        text = {p["title"]: p.get("extract", "") for p in q.get("pages", {}).values()}
        with db.tx() as con:
            for i in batch:
                title = i["wiki"]["fr"]
                for _ in range(3):
                    title = moved.get(title, title)
                con.execute("UPDATE trend SET description_fr=? WHERE id=?", (text.get(title) or " ", i["id"]))


def views(http: Http, lang: str, title: str, start: date, end: date) -> list[tuple[int, float]]:
    t = quote(title.replace(" ", "_"), safe="")
    r = http.get(f"{API}/{lang}.wikipedia/all-access/user/{t}/daily/{start:%Y%m%d}/{end:%Y%m%d}")
    if r.status_code == 404:  # no view recorded in the window
        return []
    return [
        (date(int(i["timestamp"][:4]), int(i["timestamp"][4:6]), int(i["timestamp"][6:8])).toordinal(), i["views"])
        for i in r.json()["items"]
    ]


def audience(http: Http, end: date) -> int:
    """Daily views of each whole edition: the yardstick that separates a subject's decline from Wikipedia's own."""
    n = 0
    for lang in EDITIONS:
        r = db.one(
            "SELECT MAX(day) d FROM observation WHERE entity='basket:wikipedia' AND metric='wiki_total' AND geo=?",
            (lang,),
        )
        seen = r["d"] if r else None
        if seen and end.toordinal() - seen < 1:
            continue
        start = date.fromordinal(seen) - timedelta(days=3) if seen else START
        url = f"{API.replace('per-article', 'aggregate')}/{lang}.wikipedia/all-access/user/daily/{start:%Y%m%d}00/{end:%Y%m%d}00"
        items = http.get(url).json()["items"]
        n += db.observe(("basket:wikipedia", "wiki_total", lang, date(int(t[:4]), int(t[4:6]), int(t[6:8])).toordinal(), float(i["views"]), "wikimedia")
                        for i in items for t in [i["timestamp"]])  # fmt: skip
    return n


REDIRECT = 10**7  # a day that never comes: no view of a redirect is used
MOVED = re.compile(r"moved page \[\[:?([^\]]+)\]\] to \[\[:?([^\]]+)\]\]")


def renames(http: Http, end: date) -> int:
    """Separate what readers did from what Wikipedia editors did. Three edits look exactly like an explosion of interest:

    - an article renamed: its new page-view series starts near zero, so the views of the old title are added back;
    - a redirect turned into an article: the series only means something from that day on;
    - a redirect: its own views depend on links and edits around it, so it gives no curve at all.

    Asked for every English title that rose by half in a quarter, and for the titles the catalogue marks as redirects."""
    done, breaks, n = db.kv_get("wiki_moves", {}), db.kv_get("wiki_breaks", {}), 0
    e = end.toordinal()
    jumps = db.rows(
        """SELECT entity, AVG(CASE WHEN day>?-91 THEN value END) a, AVG(CASE WHEN day<=?-91 AND day>?-365 THEN value END) b
           FROM observation WHERE metric='wiki_views' AND geo='en' AND day>?-365 GROUP BY entity HAVING a>1.5*COALESCE(b,0)""", (e, e, e, e))  # fmt: skip
    titles = {
        f"{k}:{i['id']}": i["wiki"]
        for k, items in (("trend", catalog.trends()), ("brand", catalog.brands()))
        for i in items
    }
    todo = {j["entity"] for j in jumps} | {ent for ent, w in titles.items() if "fixed" in w}
    for ent in sorted(todo):
        wiki = titles.get(ent, {})
        if ent in done or "en" not in wiki:
            continue
        params = {
            "action": "query",
            "format": "json",
            "prop": "revisions|info",
            "titles": wiki["en"],
            "rvprop": "comment|timestamp|size",
            "rvlimit": 500,
        }
        pages = http.get("https://en.wikipedia.org/w/api.php", params).json().get("query", {}).get("pages", {})
        page = next(iter(pages.values()), {})
        done[ent] = ""
        if "redirect" in page:
            breaks[ent] = REDIRECT
            continue
        revs = page.get("revisions", [])  # newest first
        for rev in revs:
            m = MOVED.search(rev.get("comment", ""))
            if m and m[2] == wiki["en"] and ":" not in m[1]:
                when = date.fromisoformat(rev["timestamp"][:10])
                if when > START:
                    n += db.observe(
                        (ent, "wiki_views", "en", d, v, "wikimedia") for d, v in views(http, "en", m[1], START, when)
                    )
                    done[ent] = f"{m[1]} until {when}"
                break
        else:
            born = next(
                (
                    new
                    for new, old in zip(revs, revs[1:], strict=False)
                    if old.get("size", 999) < 300 and new.get("size", 0) > 1500
                ),
                None,
            )
            if born and (when := date.fromisoformat(born["timestamp"][:10])) > START:
                breaks[ent] = when.toordinal()
                done[ent] = f"redirect until {when}"
    db.kv_set("wiki_moves", done)
    db.kv_set("wiki_breaks", breaks)
    return n


def queue(end: int) -> list[tuple[int, int, str, str, str, int | None]]:
    """Series to refresh: (priority, last day, entity, language, title, last day seen)."""
    last = {
        (r["entity"], r["geo"]): r["d"]
        for r in db.rows(
            "SELECT entity, geo, MAX(day) d FROM observation WHERE metric='wiki_views' GROUP BY entity, geo"
        )
    }
    empty = set(db.kv_get("wiki_empty", []))  # titles with no recorded view: asked again monthly by clearing the key
    jobs = []
    for prefix, items in (("trend", catalog.trends()), ("brand", catalog.brands())):
        for i in items:
            langs = EDITIONS if prefix == "trend" else ("en",)
            main = next((lg for lg in langs if lg in i["wiki"]), None)
            for lang in langs:
                title = i["wiki"].get(lang)
                ent = f"{prefix}:{i['id']}"
                if not title or f"{ent}/{lang}" in empty:
                    continue
                seen = last.get((ent, lang))
                is_main = prefix == "trend" and lang == main
                if seen is None or end - seen >= STALE_DAYS["main" if is_main else "other"]:
                    jobs.append((0 if is_main else 1 if prefix == "brand" else 2, seen or 0, ent, lang, title, seen))
    return sorted(jobs)


def run(http: Http, progress: Progress, budget: int = BUDGET) -> Result:
    progress("articles")
    resolve(http, "trend", catalog.trends())
    resolve(http, "brand", catalog.brands())
    end = date.fromordinal(db.today() - 1)
    audience(http, end)
    french(http)
    jobs = queue(end.toordinal())
    added, failed, empty = 0, 0, []
    for n, (_, _, ent, lang, title, seen) in enumerate(jobs[:budget]):
        progress(f"{n + 1}/{min(len(jobs), budget)}")
        # Re-read three days: the latest counts are sometimes revised.
        start = date.fromordinal(seen) - timedelta(days=3) if seen else START
        try:
            pts = views(http, lang, title, start, end)
        except SourceError:
            failed += 1
            if failed >= 5 and not added:
                raise SourceError("wikimedia.org refuses our requests for now") from None
            continue
        if not pts and seen is None:
            empty.append(f"{ent}/{lang}")
        added += db.observe((ent, "wiki_views", lang, d, v, "wikimedia") for d, v in pts)
    added += renames(http, end)
    if empty:
        db.kv_set("wiki_empty", sorted({*db.kv_get("wiki_empty", []), *empty}))
    left = max(0, len(jobs) - budget)
    return Result(
        added,
        0,
        f"{min(len(jobs), budget) - failed} series"
        + (f", {left} left for the next runs" if left else "")
        + (f", {failed} failed" if failed else ""),
    )
