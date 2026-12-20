"""What the collected evidence says about each purchase category: subjects that move, figures from studies,
where people are said to buy, and how present TikTok is in what is written about it."""

from __future__ import annotations

import re
import threading
from functools import lru_cache
from pathlib import Path

from app import catalog, db
from app.catalog.categories import CATEGORIES, OF_TREND, Category
from app.intelligence import engine, insights, now
from app.text import YOUTH, extract

PCT = re.compile(r"(?<![\w.,])(\d{1,3}(?:[.,]\d+)?)\s?(?:%|percent\b|per cent\b|pour cent\b)", re.I)
MONEY = re.compile(
    r"(?:US)?([$€£])\s?(\d[\d,. ]*\d|\d)(?:\s?(billion|million|bn|m\b|milliards?|millions?))?|(\d[\d\s.,]*)\s?(€|euros)",
    re.I,
)
NOISE = re.compile(
    r"\bp\s?[<=]|\bCI\b|cronbach|valid responses|respondents were|response rate|margin of error|marge d'erreur|sampl(?:e|ing)|cookie|subscribe|newsletter|"
    r"click|copyright|\bodds\b|regression|variance|©|méthodologie|methodology|échantillon",
    re.I,
)
SHARE = re.compile(r"\b(?:say|said|report|buy|bought|use[ds]?|prefer|choose|plan|want|spend|shop|discover|consider|own|read|play|watch|drink|eat|trust|"
                   r"déclarent|achètent|acheté|utilisent|préfèrent|veulent|dépensent|découvrent|consomment|envisagent|affirment)\w*", re.I)  # fmt: skip
UNITS = {
    w: i
    for i, w in enumerate(
        "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
    )
}
TENS = {w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
SPELLED = re.compile(
    rf"\b(?:({'|'.join(TENS)})(?:[- ]({'|'.join(list(UNITS)[1:10])}))?|({'|'.join(UNITS)}))\s+(?:percent|per cent)\b",
    re.I,
)
# Where a purchase can happen. Names come from the brand list and the tracked apps.
SHOPS = {
    "brand": ("amazon", "sephora", "ulta", "target", "walmart", "zara", "hm", "uniqlo", "primark", "asos", "zalando", "bershka", "pull-bear", "urban-outfitters", "brandy-melville",
              "edikted", "fashion-nova", "stockx", "ebay", "etsy", "ikea", "action", "flying-tiger", "muji", "miniso", "pop-mart", "olive-young", "bath-body-works", "nike", "adidas",
              "lululemon", "gymshark", "starbucks", "mcdonalds", "chipotle", "dunkin", "gap", "abercrombie", "american-eagle", "pandora"),
    "trend": ("vinted", "depop", "whatnot", "tiktok-shop", "temu", "shein", "uber-eats", "doordash", "deliveroo", "too-good-to-go", "spotify", "thrift-stores"),
}  # fmt: skip


def sentences(text: str) -> list[str]:
    return [s.strip(" -–•*\u200b") for s in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý0-9«“\"$€£])|\n+", text) if s.strip()]


def retag(force: bool = False) -> int:
    """Re-read every stored text when the catalogue changes, so that a new subject also finds its past mentions."""
    sig = (
        f"5:{len(CATEGORIES)}:{sum(len(c.words) for c in CATEGORIES.values())}:"
        + db.one("SELECT (SELECT COUNT(*) FROM trend)||':'||(SELECT COUNT(*) FROM brand) v")["v"]
    )
    if not force and db.kv_get("tagged") == sig:
        return 0
    n = 0
    for d in db.rows("SELECT id, title, text FROM document WHERE duplicate_of IS NULL"):
        ents = extract(f"{d['title']}\n{d['text']}")
        with db.tx() as con:
            con.execute("DELETE FROM mention WHERE doc_id=?", (d["id"],))
            con.executemany("INSERT INTO mention VALUES(?,?,?,?)", [(d["id"], k, v, c) for (k, v), c in ents.items()])
        n += 1
    db.kv_set("tagged", sig)
    clear()
    return n


def digits(s: str) -> str:
    """ "Fifty-seven percent" -> "57%": otherwise the first figure written in digits would be taken for it."""
    return SPELLED.sub(
        lambda m: f"{UNITS[m[3].lower()] if m[3] else TENS[m[1].lower()] + (UNITS[m[2].lower()] if m[2] else 0)}%", s
    )


def big_number(s: str) -> dict | None:
    """The figure the sentence is about: the percentage closest to the young people it names, else an amount."""
    s = digits(s)
    y = YOUTH.search(s)
    ps = [m for m in PCT.finditer(s) if 0 < float(m[1].replace(",", ".")) <= 100]
    if ps and len(ps) <= 4:  # beyond that the sentence is a table
        m = min(ps, key=lambda m: abs(m.start() - (y.start() if y else 0)))
        return {"value": float(m[1].replace(",", ".")), "unit": "%", "label": f"{m[1]}%"}
    if m := MONEY.search(s):
        return {"value": None, "unit": "money", "label": m[0].strip(" .,")}
    return None


@lru_cache(maxsize=1)
def _figures(_key: tuple) -> dict[str, list[dict]]:
    """Sentences that give a figure about young people and name the category, taken as written from their source."""
    out: dict[str, list[dict]] = {c: [] for c in CATEGORIES}
    for d in db.rows(
        "SELECT id, title, text, publisher, url, published_at, lang, meta, source FROM document WHERE audience>=1 AND duplicate_of IS NULL AND kind IN ('press','report','import')"
    ):
        meta = db.json.loads(d["meta"] or "{}")
        if meta.get("paper"):
            continue
        youth_title = bool(YOUTH.search(d["title"]))
        for s in sentences(d["text"]):
            if not 45 <= len(s) <= 330 or "|" in s or not s[0].isalnum() or NOISE.search(s):
                continue
            about = YOUTH.search(s)
            if not about and not (youth_title and SHARE.search(s)):
                continue
            num = big_number(s)
            if not num:
                continue
            for c in CATEGORIES.values():
                hit = c.pattern.search(s)
                named = hit or (c.pattern.search(d["title"]) and about)
                if not named or (c.id == "clothing" and not hit):
                    continue
                many = len(PCT.findall(s)) > 2
                score = (
                    2 * bool(about)
                    + 2 * bool(hit)
                    + bool(SHARE.search(s))
                    + (num["unit"] == "%")
                    + (d["source"] == "studies")
                    + (len(s) < 220)
                    - 2 * many
                    - 2 * s[0].islower()
                )
                year = (d["published_at"] or "")[:4]
                age = db.date.today().year - int(year) if year else 1
                if age > 3:
                    continue
                score += 2 if age == 0 else 0 if age == 1 else -3
                out[c.id].append({"text": s, **num, "score": score, "doc": d["id"], "publisher": d["publisher"], "url": d["url"], "title": d["title"],
                                  "date": (d["published_at"] or "")[:10] or None, "lang": d["lang"]})  # fmt: skip
    for fs in out.values():
        fs.sort(key=lambda f: (-f["score"], f["date"] is None, f["text"]))
        kept, words, per = [], [], {}
        for f in fs:
            w = set(re.findall(r"\w{4,}", f["text"].lower()))
            if per.get(f["doc"], 0) >= 4 or any(len(w & o) / max(len(w | o), 1) > 0.5 for o in words):
                continue
            per[f["doc"]] = per.get(f["doc"], 0) + 1
            words.append(w)
            kept.append(f)
        fs[:] = kept[:16]
    return out


def _key() -> tuple:
    r = db.one("SELECT COUNT(*) n, MAX(id) m FROM document")
    return str(db.settings.db_path), r["n"], r["m"], db.kv_get("tagged")


def figures(cid: str) -> list[dict]:
    return _figures(_key())[cid]


@lru_cache(maxsize=1)
def _talk(_key: tuple) -> dict[str, dict]:
    """Per category, over 400 days of texts that mention it: share naming TikTok, and the shops named most."""
    docs: dict[str, set[int]] = {}
    for r in db.rows("SELECT m.value v, m.doc_id d FROM mention m JOIN document d ON d.id=m.doc_id WHERE m.type='category' AND d.duplicate_of IS NULL"
                     " AND d.kind IN ('press','report','import') AND (d.published_at IS NULL OR d.published_at > date('now','-400 day'))"):  # fmt: skip
        docs.setdefault(r["v"], set()).add(r["d"])
    shops: dict[tuple[str, str], set[int]] = {}
    for kind, ids in SHOPS.items():
        for r in db.rows(
            f"SELECT value v, doc_id d FROM mention WHERE type=? AND value IN ({','.join('?' * len(ids))})",
            (kind, *ids),
        ):  # noqa: S608
            shops.setdefault((kind, r["v"]), set()).add(r["d"])
    tiktok = {r["d"] for r in db.rows("SELECT DISTINCT doc_id d FROM mention WHERE type='brand' AND value='tiktok'")}
    young = {r["id"] for r in db.rows("SELECT id FROM document WHERE audience>=1")}
    total = (
        sum(
            1
            for _ in db.rows(
                "SELECT id FROM document WHERE duplicate_of IS NULL AND kind IN ('press','report','import')"
            )
        )
        or 1
    )
    base = {k: len(v) / total for k, v in shops.items()}
    names = {("brand", b["id"]): b["name"] for b in catalog.brands()} | {
        ("trend", t["id"]): t["name"] for t in catalog.trends()
    }
    out = {}
    for cid, ds in docs.items():
        ranked = []
        for k, sd in shops.items():
            n = len(ds & sd)
            lift = n / len(ds) / max(base[k], 1e-6)
            if n >= 2 and (lift > 1.15 or n / len(ds) > 0.08):
                ranked.append({"kind": k[0], "id": k[1], "name": names.get(k, k[1]), "docs": n, "lift": round(lift, 1)})
        ranked.sort(key=lambda x: (-x["docs"] * min(x["lift"], 4) ** 0.5, x["name"]))
        out[cid] = {"docs": len(ds), "young_docs": len(ds & young), "tiktok": len(ds & tiktok), "shops": ranked[:8]}
    # Where young people are said to buy: texts about them, per sector, naming each shop or platform.
    by_sector = {
        s: set().union(*(docs.get(c.id, set()) for c in CATEGORIES.values() if c.sector == s)) & young
        for s in catalog.SECTORS
    }
    rows = [
        {
            "kind": k[0],
            "id": k[1],
            "name": names.get(k, k[1]),
            "docs": len(sd & young),
            "by": {s: len(ds & sd) for s, ds in by_sector.items()},
        }
        for k, sd in shops.items()
    ]
    out["*"] = {"docs": {s: len(ds) for s, ds in by_sector.items()}, "shops": sorted(rows, key=lambda r: -r["docs"])[:12]}  # fmt: skip
    return out


def shops() -> dict:
    return _talk(_key())["*"]


HEADLINE_DAYS = 548  # an older figure no longer describes the present, however good it is
HEADLINES = Path(__file__).resolve().parents[1] / "catalog" / "headlines.txt"


@lru_cache(maxsize=1)
def _headlines(_key: tuple) -> dict[str, dict]:
    """The hand-picked figure of each category, kept only when its words are found in a collected source."""
    flat = lambda t: re.sub(r"\s+", " ", t)  # noqa: E731
    docs = [
        {**d, "text": flat(d["text"])}
        for d in db.rows("SELECT id, title, text, publisher, url, published_at FROM document WHERE source='studies'")
    ]
    oldest = db.iso(db.today() - HEADLINE_DAYS)
    docs = [d for d in docs if not d["published_at"] or d["published_at"] >= oldest]
    out = {}
    for line in HEADLINES.read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        cid, label, words, en, fr = (x.strip() for x in line.split("|"))
        if d := next((d for d in docs if words in d["text"]), None):
            quote = next((s for s in sentences(d["text"]) if words in s), words)
            num = re.search(r"\d+", label)
            out[cid] = {"label": label, "value": float(num[0]) if num else None, "unit": "change" if label[0] in "+-" else "%", "en": en, "fr": fr, "text": quote[:420],
                        "doc": d["id"], "publisher": d["publisher"], "url": d["url"], "title": d["title"], "date": (d["published_at"] or "")[:10] or None}  # fmt: skip
    return out


QUESTIONS = HEADLINES.with_name("questions.txt")


@lru_cache(maxsize=1)
def _questions() -> dict[str, dict[str, list[str]]]:
    rows = (x.split(" | ") for x in QUESTIONS.read_text().splitlines() if x and not x.startswith("#"))
    return {cid: {"fr": fr.split("; "), "en": en.split("; ")} for cid, fr, en in rows}


def headline(cid: str) -> dict | None:
    return _headlines(_key()).get(cid)


def talk(cid: str) -> dict:
    return _talk(_key()).get(cid) or {"docs": 0, "young_docs": 0, "tiktok": 0, "shops": []}


def subjects(c: Category) -> list[dict]:
    """Tracked subjects of a category, fastest first; those without a curve last."""
    sc = engine.scores()
    own = [sc[t] for t in c.trends if t in sc]
    own += [s for t, s in sc.items() if t not in OF_TREND and s["sector"] == c.sector and c.pattern.search(s["name"])]
    return sorted(own, key=lambda s: (s["relative_g13"] is None, -(s["relative_g13"] or 0)))


def official(c: Category) -> list[dict]:
    """Eurostat and BLS series of this category: 16-24 (or under 25) against everyone."""
    rows = [r for r in insights.sector_context(None) if r["indicator"] in c.stats]
    return sorted(rows, key=lambda r: c.stats.index(r["indicator"]))


def heat(c: Category) -> float | None:
    """Median move of the category's subjects over 13 weeks, against all tracked subjects."""
    g = sorted(s["relative_g13"] for s in subjects(c) if s["relative_g13"] is not None)
    if not g:
        return None
    m = len(g) // 2
    return round(g[m] if len(g) % 2 else (g[m - 1] + g[m]) / 2, 1)


def card(c: Category) -> dict:
    subs, fig, t = subjects(c), figures(c.id), talk(c.id)
    stat = next((r for r in official(c) if r["dataset"] == "eurostat"), None)
    return {
        "id": c.id, "sector": c.sector, "en": c.en, "fr": c.fr, "heat": heat(c), "subjects": [s["id"] for s in subs],
        "rising": sum(s["stage"] in insights.RISING for s in subs), "figure": headline(c.id),
        "now": now.lists(c.id)[:1], "figures": len(fig), "docs": t["docs"], "young_docs": t["young_docs"], "tiktok": t["tiktok"],
        "official": stat and {k: stat[k] for k in ("indicator", "label", "young", "all", "year", "geo")},
    }  # fmt: skip


_reading = threading.Lock()


def cards() -> list[dict]:
    with _reading:  # two first visits at once would each read the whole corpus
        return [card(c) for c in CATEGORIES.values()]


def documents(cid: str, limit: int = 10) -> list[dict]:
    """Studies and articles about young people that name the category, studies first."""
    return db.rows(
        """SELECT d.id, d.publisher, d.kind, d.url, d.title, substr(d.text,1,280) excerpt, d.published_at, d.source, m.count
           FROM mention m JOIN document d ON d.id=m.doc_id WHERE m.type='category' AND m.value=? AND d.audience>=1 AND d.duplicate_of IS NULL
             AND d.kind IN ('press','report','import')
           ORDER BY (d.source='studies') * 2 + (d.audience=2) * 2 + MIN(m.count, 12) / 4.0 + (d.published_at > date('now','-240 day')) DESC, d.published_at DESC LIMIT ?""",
        (cid, limit),
    )


def detail(cid: str) -> dict:
    c = CATEGORIES[cid]
    brands = [b for b in insights.brands() if b["sector"] == c.sector and any(t["id"] in c.trends for t in b["trends"])]
    for b in brands:
        b["here"] = sum(t["count"] for t in b["trends"] if t["id"] in c.trends)
    brands.sort(key=lambda b: -b["here"])
    return {**card(c), "now": now.lists(cid), "live": now.live(cid), "questions": _questions()[cid], "figures": figures(cid), "shops": talk(cid)["shops"], "official": official(c), "documents": documents(cid),
            "brands": [{k: b[k] for k in ("id", "name", "here", "g13", "spark")} for b in brands[:6]]}  # fmt: skip


def clear() -> None:
    _figures.cache_clear()
    _talk.cache_clear()
    _headlines.cache_clear()
    now.clear()
