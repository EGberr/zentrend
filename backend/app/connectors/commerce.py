"""Commercial and official signals that are free to access: product databases, App Store charts, statistics offices."""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import UTC, date, datetime

from app import catalog, db
from app.connectors.base import Http, Progress, Result, SourceError

OFF = "https://search.openfoodfacts.org/search"
OBF = "https://world.openbeautyfacts.org/cgi/search.pl"
SINCE = date(2024, 1, 1)


def _day(ts: int) -> int:
    return datetime.fromtimestamp(ts, UTC).date().toordinal()


def _month(day: int) -> int:
    return date.fromordinal(day).replace(day=1).toordinal()


def _as_list(v) -> list[str]:
    if isinstance(v, str):
        v = v.split(",")
    return [str(x).split(":", 1)[-1].strip() for x in v or [] if str(x).strip()]


def fetch_products(http: Http, query: str) -> list[dict]:
    """Products matching a query, newest first, back to SINCE."""
    out: list[dict] = []
    floor = int(datetime(SINCE.year, SINCE.month, SINCE.day, tzinfo=UTC).timestamp())
    if query.startswith("obf:"):
        r = http.get(OBF, {"search_terms": query[4:], "search_simple": 1, "action": "process", "json": 1, "page_size": 200,
                           "sort_by": "created_t", "fields": "code,product_name,brands,created_t,countries_tags"}).json()  # fmt: skip
        return [p for p in r.get("products", []) if p.get("created_t", 0) >= floor]
    for page in range(1, 6):
        r = http.get(OFF, {"q": f"{query[4:]} AND created_t:[{floor} TO 9999999999]", "page_size": 1000, "page": page, "sort_by": "-created_t",
                           "fields": "code,product_name,brands,created_t,countries_tags"}).json()  # fmt: skip
        out += r.get("hits", [])
        if page >= r.get("page_count", 1):
            break
    return out


def _basket(http: Http, first: int, last: int) -> None:
    """Monthly additions to the whole database: the denominator that removes the contributors' own growth."""
    have = {r["day"] for r in db.rows("SELECT day FROM observation WHERE entity='basket:off' AND metric='listings'")}
    months, d = [], date.fromordinal(first)
    while d.toordinal() <= last:
        months.append(d)
        d = date(d.year + d.month // 12, d.month % 12 + 1, 1)
    for i, m in enumerate(months):
        if m.toordinal() in have and i < len(months) - 2:
            continue
        nxt = date(m.year + m.month // 12, m.month % 12 + 1, 1)
        a, b = (int(datetime(x.year, x.month, 1, tzinfo=UTC).timestamp()) for x in (m, nxt))
        r = http.get(OFF, {"q": f"created_t:[{a} TO {b - 1}]", "page_size": 1, "fields": "code"}).json()
        db.observe([("basket:off", "listings", "world", m.toordinal(), float(r["count"]), "openfacts")])


def run_openfacts(http: Http, progress: Progress) -> Result:
    res, failed = Result(), []
    todo = [t for t in catalog.trends() if t["off_query"]]
    progress("baseline")
    this_month = _month(db.today())
    _basket(http, SINCE.toordinal(), this_month)
    for n, t in enumerate(todo):
        progress(f"{n + 1}/{len(todo)} {t['name']}")
        try:
            products = fetch_products(http, t["off_query"])
        except SourceError:
            failed.append(t["id"])
            continue
        months: Counter[int] = Counter()
        rows = []
        for p in products:
            if not p.get("created_t"):
                continue
            day = _day(p["created_t"])
            months[_month(day)] += 1
            name = (p.get("product_name") or "").strip()
            if name and p.get("code"):
                site = "openbeautyfacts" if t["off_query"].startswith("obf:") else "openfoodfacts"
                rows.append((t["id"], name[:120], ", ".join(_as_list(p.get("brands"))[:2])[:80],
                             f"https://world.{site}.org/product/{p['code']}", day, json.dumps(_as_list(p.get("countries_tags"))[:6]), "openfacts"))  # fmt: skip
        pts, d = [], SINCE
        while d.toordinal() <= this_month:
            pts.append(
                (f"trend:{t['id']}", "listings", "world", d.toordinal(), float(months[d.toordinal()]), "openfacts")
            )
            d = date(d.year + d.month // 12, d.month % 12 + 1, 1)
        res.added += db.observe(pts)
        with db.tx() as con:
            con.execute("DELETE FROM product WHERE trend_id=? AND source='openfacts'", (t["id"],))
            con.executemany("INSERT OR IGNORE INTO product VALUES(?,?,?,?,?,?,?)", rows)
    if len(failed) == len(todo):
        raise SourceError("Open Food Facts refused every request")
    res.message = f"{len(todo) - len(failed)} trends" + (f", failed: {', '.join(failed)}" if failed else "")
    return res


# ── Apple charts ─────────────────────────────────────────────────────────────
STORES = ("us", "gb", "fr", "de", "es", "it")
APPLE = "https://rss.marketingtools.apple.com/api/v2"
CHARTS = {"music": "music/most-played/25/songs", "books": "books/top-paid/25/books"}
SEASONAL = re.compile(r"holiday|christmas|noël|noel", re.I)  # in December the US chart is nothing but carols


def _chart(http: Http, cc: str, path: str) -> list[dict]:
    return http.get(f"{APPLE}/{cc}/{path}.json").json()["feed"]["results"]


def run_appstore(http: Http, progress: Progress) -> Result:
    """Rank 1-100 in Apple's public top-free chart, stored as 101 - rank: higher is better and 0 means absent.
    The songs and books charts of the day are kept as they are, for the "right now" lists."""
    apps = {a: t["id"] for t in catalog.trends() for a in t["apps"]}
    today, res, failed, tops = db.today(), Result(), 0, {}
    if db.kv_get("app_chart_feed") != 2:  # the first versions also used charts by genre: keep one measure over time
        with db.tx() as con:
            con.execute("DELETE FROM observation WHERE metric='app_chart'")
            con.execute(
                "INSERT OR IGNORE INTO observation SELECT entity, 'app_chart', geo, day, value, source FROM observation WHERE metric='app_overall'"
            )
        db.kv_set("app_chart_feed", 2)
    for cc in STORES:
        progress(cc)
        try:
            rows = _chart(http, cc, "apps/top-free/100/apps")
        except (SourceError, ValueError, KeyError):
            failed += 1
            continue
        rank = {r["id"]: n for n, r in enumerate(rows, 1)}
        points = [(f"trend:{t}", 101.0 - rank[a] if a in rank else 0.0) for a, t in apps.items()]
        res.added += db.observe((e, "app_chart", cc, today, v, "appstore") for e, v in points)
        db.observe((e, "app_overall", cc, today, v, "appstore") for e, v in points if v)
        tops.setdefault("apps", {})[cc] = [
            {"name": r["name"], "by": r["artistName"], "url": r["url"]} for r in rows[:10]
        ]
        for kind, path in CHARTS.items():
            try:
                rows = _chart(http, cc, path)
            except (SourceError, ValueError, KeyError):
                continue
            rows = [r for r in rows if not any(SEASONAL.search(g["name"]) for g in r.get("genres", []))]
            tops.setdefault(kind, {})[cc] = [
                {"name": r["name"], "by": r["artistName"], "url": r["url"]} for r in rows[:10]
            ]
    if failed == len(STORES):
        raise SourceError("Apple's chart feed is unavailable")
    db.kv_set("apple_charts", {"day": db.iso(today), "charts": tops})
    res.message = f"{len(STORES) - failed} markets, {len(apps)} apps"
    return res


# ── statistics offices ───────────────────────────────────────────────────────
EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/isoc_ec_ibgs"
EUROSTAT_ITEMS = {
    "I_BCBW": "beauty", "I_BCLOT1": "fashion", "I_BFDS": "food", "I_BFDR": "food", "I_BMED1": "wellness", "I_BSPG": "wellness",
    "I_BEEQU1": "tech", "I_BHARD1": "tech", "I_BGAMES2": "play", "I_BTICK2": "play", "I_BBOOKNLG": "play", "I_BFURN1": "home",
    "I_BMUSS2": "apps", "I_BFLMS2": "apps", "I_BHLFTS2": "apps",
}  # fmt: skip


def jsonstat(d: dict) -> list[dict]:
    """Flatten a JSON-stat 2.0 cube into rows."""
    ids, size = d["id"], d["size"]
    cats = [sorted(d["dimension"][k]["category"]["index"], key=d["dimension"][k]["category"]["index"].get) for k in ids]
    out = []
    for flat, v in d["value"].items():
        n, row = int(flat), {}
        for k, s, c in zip(reversed(ids), reversed(size), reversed(cats), strict=True):
            n, r = divmod(n, s)
            row[k] = c[r]
        out.append({**row, "value": v})
    return out


def run_eurostat(http: Http, progress: Progress) -> Result:
    params = [("format", "JSON"), ("unit", "PC_IND"), ("ind_type", "Y16_24"), ("ind_type", "IND_TOTAL")]
    params += [("indic_is", k) for k in EUROSTAT_ITEMS]
    d = http.get(EUROSTAT, params).json()  # type: ignore[arg-type]
    labels = d["dimension"]["indic_is"]["category"]["label"]

    def short(k: str) -> str:
        s = labels[k].split(": ", 1)[-1] if ": " in labels[k] else labels[k]
        return s.replace(" (as of 2024)", "").replace(" (last 3 months)", "")

    rows = [("eurostat", r["indic_is"], short(r["indic_is"]), EUROSTAT_ITEMS[r["indic_is"]], r["geo"],
             "16-24" if r["ind_type"] == "Y16_24" else "all", int(r["time"]), r["value"], "% of individuals, last 3 months") for r in jsonstat(d)]  # fmt: skip
    with db.tx() as con:
        con.executemany("INSERT OR REPLACE INTO stat VALUES(?,?,?,?,?,?,?,?,?)", rows)
    return Result(len(rows), 0, f"updated {d.get('updated', '')[:10]}")


BLS = {
    "APPAREL": ("fashion", "Apparel and services"), "FOOTWEAR": ("fashion", "Footwear"), "PERSCARE": ("beauty", "Personal care"),
    "FOODHOME": ("food", "Food at home"), "FOODAWAY": ("food", "Food away from home"), "ALCBEVG": ("food", "Alcoholic beverages"),
    "ENTRTAIN": ("play", "Entertainment"), "HHFURNSH": ("home", "Household furnishings"), "TRANS": ("mobility", "Transportation"), "TOTALEXP": ("all", "Total spending"),
}  # fmt: skip


def run_bls(http: Http, progress: Progress) -> Result:
    """US Consumer Expenditure Survey: yearly dollars per household, reference person under 25 vs everyone."""
    rows = []
    for code, (sector, label) in BLS.items():
        for lb, age in (("LB0402M", "<25"), ("LB0401M", "all")):
            d = http.get(f"https://api.bls.gov/publicAPI/v1/timeseries/data/CXU{code}{lb}").json()
            if d.get("status") != "REQUEST_SUCCEEDED":
                raise SourceError(f"BLS: {(d.get('message') or ['daily quota reached'])[0]}")
            for p in d["Results"]["series"][0]["data"]:
                try:
                    rows.append(
                        (
                            "bls",
                            code,
                            label,
                            sector,
                            "US",
                            age,
                            int(p["year"]),
                            float(p["value"]),
                            "USD per household per year",
                        )
                    )
                except ValueError:
                    continue
    with db.tx() as con:
        con.executemany("INSERT OR REPLACE INTO stat VALUES(?,?,?,?,?,?,?,?,?)", rows)
    return Result(len(rows), 0, "Consumer Expenditure Survey")
