"""Evidence: the only material an answer may use. Each item has a stable ID that citations point to.

T = measured trend · D = document · O = official statistic · B = brand
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

from app import db
from app.catalog.categories import CATEGORIES
from app.intelligence import categories, engine, insights, now
from app.rag.index import Hit, search

STAGE = {
    "weak": ("weak signal", "signal faible"), "emerging": ("emerging trend", "tendance émergente"), "growing": ("growing, already visible", "en croissance, déjà visible"),
    "mature": ("mature trend", "tendance mature"), "niche": ("stable niche", "niche stable"), "buzz": ("short-lived buzz, now fading", "buzz temporaire, en retombée"),
    "declining": ("declining", "en recul"), "unknown": ("not enough history", "pas assez d'historique"),
}  # fmt: skip
MARKET = {
    "translating": ("attention comes with a rising commercial signal", "l'attention s'accompagne d'un signal commercial en hausse"),
    "late": ("the commercial signal rises while attention falls: supply is arriving late", "le signal commercial monte alors que l'attention baisse : l'offre arrive tard"),
    "present": ("products exist, but the commercial signal is not rising", "des produits existent, mais le signal commercial ne monte pas"),
    "interest_only": ("interest without commercial evidence, although it was measured", "de l'intérêt sans preuve commerciale, alors que celle-ci a été mesurée"),
    "unmeasured": ("no commercial source covers it: nothing can be said about sales", "aucune source commerciale ne le couvre : rien à conclure sur les ventes"),
}  # fmt: skip


@dataclass
class Item:
    id: str
    kind: str
    title: str
    text: str
    url: str = ""
    publisher: str = ""
    date: str | None = None
    key: str = ""
    data: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


def signed(v: float | None) -> str:
    return "n/a" if v is None else f"{v:+.0f}%"


def trend_text(s: dict, name: str) -> str:
    """Plain facts about a trend, in English, with the meaning of every number."""
    c, parts = (
        s["curve"],
        [
            f"{name} (sector: {s['sector']}). Stage: {STAGE[s['stage']][0]}. "
            + (f" Commercial reading: {MARKET[s['market']][0]}." if s["commerce"] else "")
        ],
    )
    if c:
        parts.append(f"Wikipedia attention (curiosity, all ages): about {c['level']} views a week; last 13 weeks {signed(c['g13'])} vs the previous 13; "
                     f"same quarter last year {signed(c['yoy']) if (c['yoy'] or 0) < 1000 else 'no comparable level, the subject is new'}; now at {c['position']}% of its peak, reached {c['since_peak']} weeks ago.")  # fmt: skip
    if s["talk"]:
        parts.append(
            f"Bluesky conversation: about {s['talk']['rate']} posts a day; recent change {signed(s['talk']['growth'])} relative to other trends."
        )
    v = s["voice"]
    if v["sample"] >= 30 and v["intent"] is not None:
        parts.append(f"Consumer voice ({v['sample']} posts in the latest sample): {v['intent']}% state a purchase or an intent to buy or try, {v['fatigue']}% express fatigue"
                     + (f", average tone {v['tone']} on a -1 to 1 scale." if v["tone"] is not None else "."))  # fmt: skip
    for k in s["commerce"]:
        if k["id"] == "listings":
            parts.append(
                f"Shelf signal (Open Food/Beauty Facts): {k['n']} new products in the last 6 full months vs {k['prior']} a year earlier; share of all additions {signed(k['growth'])}. This is availability, not sales."
            )
        elif k["id"] == "app_chart":
            ranks = (
                ", ".join(f"{g.upper()} #{r}" for g, r in k["ranks"].items())
                or "absent from the top 100 of the 6 tracked markets"
            )
            parts.append(f"App Store, best rank today in the top free chart: {ranks}. Downloads rank, not revenue.")
        else:
            parts.append(f"Imported {k['id']} file: last quarter {signed(k['growth'])}.")
    parts.append(f"Press: {s['press']['d90']} articles in 90 days from {s['press']['publishers']} publishers.")
    parts.append(
        f"Scores: popularity {s['popularity']}/100, velocity {s['velocity'] if s['velocity'] is not None else 'n/a'}/100 (50 = moves like the other trends), confidence {s['confidence']}/100. Data up to {s['asof']}."
    )
    return " ".join(parts)


class Evidence:
    """Collects items for one answer and hands out IDs."""

    def __init__(self) -> None:
        self.items: list[Item] = []
        self._by_key: dict[str, Item] = {}
        self._n = {"T": 0, "D": 0, "O": 0, "B": 0}

    def _add(self, prefix: str, key: str, **kw) -> Item:
        if key in self._by_key:
            return self._by_key[key]
        self._n[prefix] += 1
        it = Item(id=f"{prefix}{self._n[prefix]}", key=key, **kw)
        self.items.append(it)
        self._by_key[key] = it
        return it

    def trend(self, tid: str, with_forecast: bool = False) -> Item | None:
        s = engine.scores().get(tid)
        if not s:
            return None
        text = trend_text(s, s["name"])
        if with_forecast and (f := engine.curve(tid)["forecast"]):
            text += (f" 13-week projection: {signed(f['change_pct'])} (model: {f['model']}; typical past error on this series {f['error_pct']}%; "
                     f"{'no better than assuming no change' if f['model'] == 'flat' else str(round(f['skill'] * 100)) + '% less error than assuming no change'}).")  # fmt: skip
        for r in now.about(f"trend:{tid}")[:2]:
            text += f" Current ranking ({r['publisher']}, {r['date']}): {r['en']}."
        if not s["commerce"] and not now.about(f"trend:{tid}"):
            text += " No commercial source is connected for this trend: nothing can be said about sales."
        return self._add("T", f"trend:{tid}", kind="trend", title=s["name"], text=text, date=s["asof"],
                         data={k: s[k] for k in ("stage", "market", "popularity", "velocity", "confidence", "spark", "sector", "name_fr")} | {"trend": tid})  # fmt: skip

    def doc(self, h: Hit) -> Item:
        return self._add("D", f"chunk:{h.chunk_id}", kind=h.kind, title=h.title, text=h.text, url=h.url, publisher=h.publisher,
                         date=(h.published_at or "")[:10] or None, data={"ranks": h.ranks, "score": round(h.score, 3)})  # fmt: skip

    def docs(self, query: str, k: int = 6, **kw) -> list[Item]:
        return [self.doc(h) for h in search(query, k=k, **kw)]

    def category(self, cid: str, k: int = 3) -> list[Item]:
        """What the corpus says of a purchase category: its key figures, then who and what is named with it."""
        c = CATEGORIES[cid]
        head, figs = categories.headline(cid), categories.figures(cid)
        out, seen = [], set()
        for f in ([head] if head else []) + figs:
            if f["text"][:60] in seen or len(out) >= k:
                continue
            seen.add(f["text"][:60])
            out.append(self._add("D", f"figure:{f['doc']}:{f['text'][:60]}", kind="report", title=f["title"], text=f["text"], url=f["url"],
                                 publisher=f["publisher"], date=f["date"], data={"category": cid}))  # fmt: skip
        t = categories.talk(cid)
        if t["docs"] >= 5:
            shops = ", ".join(f"{s['name']} ({s['docs']})" for s in t["shops"][:6]) or "none stands out"
            text = (f"{c.en}: {t['docs']} studies and articles collected over 13 months name this category, {t['young_docs']} of them about young people; {t['tiktok']} also name TikTok. "
                    f"Shops, platforms and brands most named with it (number of texts): {shops}. This is how often they are written about, not sales and not TikTok views.")  # fmt: skip
            self._add(
                "T",
                f"category:{cid}",
                kind="category",
                title=c.en,
                text=text,
                date=db.iso(db.today()),
                data={"category": cid, "name_fr": c.fr},
            )
        return out

    def now(self, cats: list[str], each: int = 8) -> list[Item]:
        """What sells, is searched or is played at the moment, one item per ranking it was read in."""
        by_doc: dict[int, list[tuple[str, dict]]] = {}
        for c in cats:
            for x in now.lists(c)[:each]:
                by_doc.setdefault(x["doc"], []).append((c, x))
        out = []
        for doc, rows in by_doc.items():
            x = rows[0][1]
            who = {"teens": "US teens", "young": "Gen Z", "all": "all ages"}
            lines = "; ".join(f"{r['name']} ({CATEGORIES[c].en.lower()}, {who[r['who']]}): {r['en']}" for c, r in rows)
            out.append(self._add("D", f"now:{doc}:{'.'.join(sorted({c for c, _ in rows}))}", kind="report", title=x["title"], url=x["url"], publisher=x["publisher"], date=x["date"],
                                 text=f"Current ranking, read on {x['date']}. {lines}.", data={"now": True, "rows": [r for _, r in rows]}))  # fmt: skip
        if len(cats) <= 2:
            for c in cats:
                if not (chart := now.live(c)):
                    continue
                read = chart["kind"] == "read"
                what = {"read": "most-read articles of the category on Wikipedia", "music": "most played songs on Apple Music", "books": "best-selling e-books on Apple Books", "apps": "most downloaded free iPhone apps"}[chart["kind"]]  # fmt: skip
                lists = "; ".join(
                    f"{k.upper()}: " + ", ".join(f"{n}. {r['name']}" + ("" if read else f" ({r['by']})") for n, r in enumerate(rows[:6], 1))
                    for k, rows in list(chart["countries"].items())[:2]
                )  # fmt: skip
                out.append(self._add("D", f"live:{c}", kind="report", title=f"{CATEGORIES[c].en}: chart of the day", publisher="Wikipedia" if read else "Apple", date=chart["day"],
                                     url="https://pageviews.wmcloud.org/topviews/" if read else "https://rss.marketingtools.apple.com/", text=f"Chart of {chart['day']}, {what}, all ages. {lists}."))  # fmt: skip
        return out

    def tiktok(self) -> Item | None:
        """The categories whose coverage names TikTok most often."""
        rows = [(CATEGORIES[c], categories.talk(c)) for c in CATEGORIES if c not in ("social-apps", "shopping-apps")]
        rows = sorted(((t["tiktok"] / t["docs"], c, t) for c, t in rows if t["docs"] >= 20), key=lambda r: -r[0])[:8]
        if not rows:
            return None
        lines = "; ".join(f"{c.en}: {t['tiktok']} of {t['docs']} texts ({s * 100:.0f}%)" for s, c, t in rows)
        return self._add("T", "tiktok:categories", kind="category", title="TikTok in each category", date=db.iso(db.today()), data={},
                         text=f"Purchase categories whose studies and articles name TikTok most often, over 13 months. {lines}. This is how often they are written about together, not sales and not views.")  # fmt: skip

    def official(self, sector: str, geo: str = "EU27_2020", limit: int = 4, only: tuple[str, ...] = ()) -> list[Item]:
        out = []
        for r in [
            r for r in insights.sector_context(None if only else sector, geo) if not only or r["indicator"] in only
        ][:limit]:
            who = "16-24 year-olds" if r["dataset"] == "eurostat" else "households with a reference person under 25"
            area = "the EU" if r["geo"] == "EU27_2020" else r["geo"]
            unit = "% bought it online in the last 3 months" if r["dataset"] == "eurostat" else " dollars a year"
            text = f"{r['label']}: {r['young']:g}{unit} among {who} in {area} in {r['year']}"
            text += f", against {r['all']:g} for everyone" if r["all"] is not None else ""
            text += f"; it was {r['from']:g} in {r['from_year']}." if r["from_year"] != r["year"] else "."
            src = (
                "Eurostat isoc_ec_ibgs"
                if r["dataset"] == "eurostat"
                else "US Bureau of Labor Statistics, Consumer Expenditure Survey"
            )
            url = (
                "https://ec.europa.eu/eurostat/databrowser/view/isoc_ec_ibgs"
                if r["dataset"] == "eurostat"
                else "https://www.bls.gov/cex/"
            )
            out.append(self._add("O", f"stat:{r['dataset']}:{r['indicator']}:{r['geo']}", kind="official", title=r["label"], text=text, url=url,
                                 publisher=src, date=str(r["year"]), data={"series": r["series"], "young": r["young"], "all": r["all"]}))  # fmt: skip
        return out

    def brand(self, b: dict) -> Item:
        sc = engine.scores()
        linked = (
            ", ".join(f"{sc[t['id']]['name']} ({t['count']} articles, {STAGE[t['stage']][0]})" for t in b["trends"][:6])
            or "none"
        )
        gaps = ", ".join(sc[t]["name"] for t in b["gaps"]) or "none"
        text = (f"{b['name']} (sector: {b['sector']}): {b['articles']} articles in 90 days; Wikipedia curiosity {signed(b['g13'])} over 13 weeks, {signed(b['yoy'])} vs last year. "
                f"Trends named in the same articles: {linked}. Rising trends of its sector never seen with it in the collected press, while other brands are: {gaps}. "
                f"{'Enough coverage to read this gap as a lead to check.' if b['gap_reliable'] else 'Too little coverage to read this gap.'} It does not prove the brand is inactive.")  # fmt: skip
        return self._add("B", f"brand:{b['id']}", kind="brand", title=b["name"], text=text, date=db.iso(db.today()),
                         data={"brand": b["id"], "gaps": b["gaps"], "articles": b["articles"], "reliable": b["gap_reliable"]})  # fmt: skip

    def pack(self) -> str:
        return "\n\n".join(
            f"[{i.id}] {i.title}"
            + (f" — {i.publisher}" if i.publisher else "")
            + (f", {i.date}" if i.date else "")
            + f"\n{i.text}"
            for i in self.items
        )
