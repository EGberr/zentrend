"""Discovery: consumer subjects nobody added to the watchlist.

1. Wikipedia's most-read articles per country, kept when their description names a consumer good or habit.
2. Their own history is read, and only abnormal, sustained rises are kept.
3. Google's public "Trending now" feed is matched against tracked trends and brands.
"""

from __future__ import annotations

import json
import re
import statistics
from datetime import date, timedelta

from app import catalog, db
from app.catalog import slugify
from app.connectors.base import Http, Progress, Result, SourceError
from app.connectors.wikimedia import views
from app.text import extract

COUNTRIES = {"US": "en", "GB": "en", "CA": "en", "AU": "en", "FR": "fr", "DE": "de", "ES": "es", "IT": "it"}
MAX_HISTORIES = 60  # the history of each candidate costs one request

SECTOR_RULES = [
    ("beauty", r"cosmetic|skin ?care|perfume|fragrance|make-?up|hair(?:style| care|cut)|nail|beauty"),
    ("fashion", r"fashion|cloth|garment|footwear|shoe|sneaker|handbag|jewel|textile|luxury|trousers|dress|apparel"),
    (
        "food",
        r"drink|beverage|dish\b|dessert|food|snack|confection|chocolate|candy|cocktail|coffee|\btea\b|noodle|cuisine|bread|cheese|sauce|fruit|soda|restaurant chain|bakery",
    ),
    (
        "wellness",
        r"supplement|dietary|exercise|fitness|workout|wellness|yoga|diet\b|vitamin|nootropic|racket sport|racquet",
    ),
    ("play", r"\btoys?\b|doll|plush|card game|board game|collectible|puzzle|tabletop|hobby|craft"),
    ("tech", r"smartphone|headphones?|earbuds|console|wearable|camera|gadget|consumer electronics|smartwatch"),
    (
        "apps",
        r"mobile app|social network|social media (?:app|service|platform)|online marketplace|dating app|shopping app|e-commerce",
    ),
    ("home", r"household|furniture|interior design|home appliance|kitchen appliance|cookware|drinkware|aesthetic\b"),
]
EXCLUDE = re.compile(
    r"film|television|\btv\b|series|season|episode|album|song|singer|actor|actress|footballer|player|politician|war\b|murder|born|"
    r"company founder|chef\b|businessman|businesswoman|model\b|novel|band\b|rapper|youtuber|holiday|festival|species|genus|virus|disease|"
    r"competition|tournament|championship|family|person|list of|video game|multinational|conglomerate|presenter|wrestl|designer|sitcom|musical|\bplay by|"
    r"pageant|contest|contestant|victim|criminal|convicted|killed|death|disappear|legislat|parliament|government|\(\d{4}|\d{4}\s*[-–]|chamber|piece of furniture|political|court\b|military|religio|organi[sz]ation|edition", re.I)  # fmt: skip


# Games, films, series and books are read about the week they come out: they feed the "right now" lists directly.
CULTURE = [
    ("video-games", r"video game|jeu vidéo"),
    (
        "video-streaming",
        r"\b(?:film|television series|tv series|web series|television show|miniseries|limited series|anime)\b",
    ),
    ("books", r"\b(?:novel|book series|manga series|book by)\b"),
]
NOT_CULTURE = re.compile(
    r"\bactor|actress|director|producer|singer|born|company|developer|character|list of|season|franchise|\bin film\b|term|festival|award|event|publisher|character", re.I)  # fmt: skip


def culture(description: str) -> str | None:
    if not description or NOT_CULTURE.search(description):
        return None
    return next((c for c, pat in CULTURE if re.search(pat, description, re.I)), None)


def classify(description: str) -> str | None:
    if not description or EXCLUDE.search(description):
        return None
    return next((s for s, pat in SECTOR_RULES if re.search(pat, description, re.I)), None)


def burst(pts: list[tuple[int, float]], end: int) -> dict | None:
    """Last 14 days against the same article's usual level. Medians, so a one-day spike does not count."""
    recent = [v for d, v in pts if d > end - 14]
    base = [v for d, v in pts if end - 194 < d <= end - 28]
    if len(recent) < 10 or len(base) < 60:
        return None
    r, b = statistics.median(recent), statistics.median(base)
    last_year = [v for d, v in pts if end - 365 - 14 < d <= end - 365 + 14]
    seasonal = bool(last_year) and statistics.median(last_year) > 0.6 * r
    return {"recent": r, "base": b, "ratio": r / max(b, 1), "seasonal": seasonal}


def run(http: Http, progress: Progress) -> Result:
    end = date.fromordinal(db.today() - 1)
    seen: dict[tuple[str, str], dict] = {}
    for cc, lang in COUNTRIES.items():
        progress(cc)
        for back in (1, 6):
            d = end - timedelta(days=back)
            try:
                r = http.get(
                    f"https://wikimedia.org/api/rest_v1/metrics/pageviews/top-per-country/{cc}/all-access/{d:%Y/%m/%d}",
                    retries=1,
                )
                arts = r.json()["items"][0]["articles"] if r.status_code == 200 else []
            except (SourceError, ValueError, KeyError):
                continue
            for a in arts:
                if a["project"] == f"{lang}.wikipedia" and ":" not in a["article"]:
                    e = seen.setdefault((lang, a["article"].replace("_", " ")), {"countries": {}})
                    e["countries"][cc] = min(a["rank"], e["countries"].get(cc, 9999))
    if not seen:
        raise SourceError("no country ranking available")

    tracked = {(lg, t) for x in catalog.trends() + catalog.brands() for lg, t in x["wiki"].items()}
    candidates, read = [], {}
    for lang in sorted({k[0] for k in seen}):
        titles = [t for lg, t in seen if lg == lang and (lang, t) not in tracked]
        for i in range(0, len(titles), 50):
            progress(f"{lang} {i}/{len(titles)}")
            q = http.get(f"https://{lang}.wikipedia.org/w/api.php", {"action": "query", "format": "json", "prop": "description|pageprops", "ppprop": "wikibase_item",
                                                                    "titles": "|".join(titles[i : i + 50])}).json()  # fmt: skip
            pages = list(q.get("query", {}).get("pages", {}).values())
            if lang != "en":  # English descriptions from Wikidata keep one set of rules
                qids = [p["pageprops"]["wikibase_item"] for p in pages if p.get("pageprops")]
                if qids:
                    w = http.get("https://www.wikidata.org/w/api.php", {"action": "wbgetentities", "format": "json", "ids": "|".join(qids),
                                                                       "props": "descriptions|labels|sitelinks", "languages": "en", "sitefilter": "enwiki"}).json()["entities"]  # fmt: skip
                    for p in pages:
                        ent = w.get(p.get("pageprops", {}).get("wikibase_item", ""), {})
                        p["description"] = ent.get("descriptions", {}).get("en", {}).get("value", "")
                        p["label_en"] = ent.get("labels", {}).get("en", {}).get("value", p["title"])
            for p in pages:
                if cid := culture(p.get("description", "")):
                    name = re.sub(
                        r"\s*\((?:[^)]*(?:film|video game|jeu|series|série|novel|roman)[^)]*|\d{4})\)$", "", p["title"]
                    )
                    for cc, rank in seen[(lang, p["title"])]["countries"].items():
                        read.setdefault(cid, {}).setdefault(cc.lower(), []).append(
                            {"name": name, "rank": rank, "what": p["description"], "url": f"https://{lang}.wikipedia.org/wiki/{p['title'].replace(' ', '_')}"}
                        )  # fmt: skip
                if sector := classify(p.get("description", "")):
                    candidates.append((lang, p["title"], p.get("label_en", p["title"]), sector, p["description"]))

    for by_country in read.values():
        for cc, rows in by_country.items():
            by_country[cc] = sorted(rows, key=lambda r: r["rank"])[:10]
    if read:
        db.kv_set("most_read", {"day": end.isoformat(), "lists": read})

    # best ranks first: they matter most if the budget is short
    candidates.sort(key=lambda c: min(seen[(c[0], c[1])]["countries"].values()))
    candidates = candidates[:MAX_HISTORIES]
    found = []
    for n, (lang, title, label, sector, desc) in enumerate(candidates):
        if n % 10 == 0:
            progress(f"history {n}/{len(candidates)}")
        try:
            pts = views(http, lang, title, end - timedelta(days=400), end)
        except SourceError:
            continue
        b = burst(pts, end.toordinal())
        if b and b["ratio"] >= 1.5 and b["recent"] >= 100 and not b["seasonal"]:
            found.append({"id": slugify(label), "title": title, "name": label, "lang": lang, "sector": sector, "description": desc,
                          "countries": seen[(lang, title)]["countries"], "url": f"https://{lang}.wikipedia.org/wiki/{title.replace(' ', '_')}",
                          **{k: round(v, 2) for k, v in b.items() if k != "seasonal"},
                          "spark": [round(statistics.mean(v for _, v in pts[i : i + 7])) for i in range(max(0, len(pts) - 182), len(pts) - 6, 7)]})  # fmt: skip
    best: dict[str, dict] = {}
    for f in sorted(found, key=lambda f: -f["ratio"]):
        best.setdefault(f["id"], f)
    db.kv_set(
        "discoveries",
        {"day": end.isoformat(), "scanned": len(seen), "consumer": len(candidates), "items": list(best.values())[:40]},
    )
    return Result(len(best), 0, f"{len(seen)} articles scanned, {len(candidates)} consumer subjects")


def run_google(http: Http, progress: Progress) -> Result:
    from defusedxml import ElementTree as ET

    ns = {"ht": "https://trends.google.com/trending/rss"}
    out, hits = [], []
    for cc in ("US", "GB", "FR", "DE", "ES", "IT"):
        r = http.get("https://trends.google.com/trending/rss", {"geo": cc})
        for it in ET.fromstring(r.content).iter("item"):
            title = it.findtext("title", "")
            traffic = int(re.sub(r"\D", "", it.findtext("ht:approx_traffic", "0", ns)) or 0)
            news = " ".join(x.text or "" for x in it.iter("{https://trends.google.com/trending/rss}news_item_title"))
            ents = extract(f"{title} {news}")
            out.append(
                {
                    "term": title,
                    "geo": cc,
                    "traffic": traffic,
                    "match": [f"{k}:{v}" for k, v in ents if k != "audience"],
                }
            )
            for k, v in ents:
                if k in ("trend", "brand") and (k, v) in extract(title):
                    hits.append((f"{k}:{v}", "gt_trending", cc.lower(), db.today(), float(traffic), "google_trending"))
    db.observe(hits)
    db.kv_set("google_trending", {"day": db.iso(db.today()), "items": out})
    return Result(len(hits), 0, f"{len(out)} trending searches, {len(hits)} about tracked subjects")


def adopt(candidate_id: str) -> str:
    """Promote a discovery to a tracked trend."""
    c = next((i for i in (db.kv_get("discoveries") or {}).get("items", []) if i["id"] == candidate_id), None)
    if c is None:
        raise KeyError(candidate_id)
    with db.tx() as con:
        con.execute(
            "INSERT OR IGNORE INTO trend(id,name,name_fr,sector,description,aliases,query,wiki,origin,created_at) VALUES(?,?,?,?,?,?,?,?, 'discovered', ?)",
            (c["id"], c["name"], c["title"] if c["lang"] == "fr" else c["name"], c["sector"], c["description"],
             json.dumps([re.sub(r"\s*\(.*\)", "", c["name"]).lower()], ensure_ascii=False), re.sub(r"\s*\(.*\)", "", c["name"]).lower(),
             json.dumps({c["lang"]: c["title"]}, ensure_ascii=False), db.now()),
        )  # fmt: skip
    return c["id"]
