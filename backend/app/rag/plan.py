"""Question understanding without a model: intent, sector, trends and brands named, then the evidence to gather.

Deterministic on purpose. The same question always gathers the same evidence, it costs nothing, and the plan is
shown to the user. The language model only writes."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from app.catalog.categories import CATEGORIES, OF_TREND, find
from app.intelligence import categories, engine, insights
from app.rag.evidence import Evidence
from app.text import extract

SECTOR_WORDS = {
    "beauty": r"beaut|skincare|skin care|soin|cosm[eé]t|maquillage|makeup|make-up|parfum|fragrance|hair|cheveu",
    "fashion": r"\bmode\b|fashion|v[eê]tement|cloth|shoe|chaussure|sneaker|bijou|jewel|\bsacs?\b|\bbags?\b",
    "food": r"food|boisson|drink|beverage|aliment|snack|manger|\beat|caf[eé]|coffee|cuisine",
    "wellness": r"wellness|bien-[eê]tre|sant[eé]|health|fitness|sport|suppl[eé]ment|compl[eé]ment|sommeil|sleep",
    "tech": r"\btech|gadget|[eé]lectronique|device|appareil",
    "play": r"\bjeux?\b|\bjou(?:e|er|ent|eurs?)\b|\bgam(?:e|es|ing|ers?)\b|jouet|\btoys?\b|collect|culture|livre|book|loisir|hobby",
    "home": r"maison|\bhome\b|d[eé]co|furniture|meuble|lifestyle",
    "apps": r"\bapps?\b|application|service|fintech|marketplace",
}
INTENTS = [  # first match wins
    ("brand_gap", r"marques?.{0,60}(?:manqu|rat|risqu|retard|opportunit)|brands?.{0,60}(?:miss|risk|late|behind|opportunit)|concurren|competitor"),
    ("white_space", r"pas encore.{0,40}(?:distribu|vend|rayon|mainstream)|not yet.{0,40}(?:distribut|sold|shelves|mainstream)|opportunit|white space|sous-exploit|underserved"),
    ("commercial", r"commerc|ventes?\b|vend|achat|achet|sales|sell|buy|purchas|convert|tradui|translat|demande"),
    ("fading", r"d[eé]clin|retomb|essouffl|passer? de mode|fading|declin|dying|buzz|temporaire|fad\b|over\b"),
    ("rising", r"acc[eé]l[eé]r|mont|hausse|[eé]merg|prochaine|next|rising|grow|croissan|accelerat|upcoming|vira(?:l|ux)|trending|en ce moment|right now|signal|faible|weak"),
    ("compare", r"compar|versus|\bvs\b|diff[eé]ren|plut[oô]t que|rather than"),
]  # fmt: skip
# How people ask about a category without using its name. Only for questions: in an article these words say too little.
ASKED = [
    ("video-games", r"\b(?:[àa] quoi|quels?|what|which)\b.{0,30}\b(?:jou(?:e|er|ent)\b|jeux?\b|games?\b|play(?:s|ing)?\b)(?!.{0,12}(?:sport|foot|tennis|padel))|\bgta\b|\bgaming\b"),
    ("social-apps", r"r[ée]seau(?:x)?\b|social (?:network|platform|app|media)|quelles? applis?|which apps?"),
    ("music", r"[ée]coute(?:nt)?\b|artistes?\b|chansons?|\blisten|\bsongs?\b|\bartists?\b"),
    ("video-streaming", r"regarde(?:nt)?\b|\bs[ée]ries?\b|\bfilms?\b|\bwatch(?:es|ing)?\b|\bmovies?\b|\bshows\b"),
    ("books", r"\blit\b|lisent|\bread(?:s|ing)?\b"),
]  # fmt: skip
# Questions that cut across categories: what to search for, and whose "right now" lists to bring.
TOPICS = {
    "gifts": (
        r"cadeaux?\b|\bno[ëe]l\b|\bgifts?\b|christmas|holiday (?:season|shopping|gift)|no[ëe]l",
        "Gen Z holiday gifts Christmas 2026 shopping budget cadeaux Noël jeunes",
        ["hobbies", "collectibles", "gaming-hardware", "skincare"],
        120,
    ),
    "tiktok": (
        r"tiktok.{0,60}(?:cat[ée]gor|produits?\b|products?\b|vend|sell|ach[eè]t|buy)|(?:cat[ée]gor|produits?\b|products?\b|vend|sell|sold|ach[eè]t|buy).{0,60}tiktok",
        "TikTok Shop best-selling products categories Gen Z buy after seeing on TikTok",
        [
            "shopping-apps",
            "fragrance",
            "skincare",
            "haircare",
            "supplements",
            "energy-drinks",
            "sleep",
            "smart-home",
            "gaming-hardware",
        ],
        400,
    ),
    "social": (
        r"r[ée]seau(?:x)? soc.{0,50}(?:utilis|pr[ée]f|plus|popul)|quels? r[ée]seau|(?:most|which|favou?rite|use).{0,40}(?:social (?:network|media|app|platform))",
        "share of teens who use YouTube TikTok Instagram Snapchat every day",
        [],
        400,
    ),
    "spending": (
        r"combien.{0,40}(?:d[ée]pens|budget)|budget|pouvoir d'achat|how much.{0,40}spend|spending power|par mois|a month",
        "dépenses mensuelles budget des jeunes 18-25 ans par mois young adults monthly spending budget",
        [],
        400,
    ),
}
WRITTEN = ["press", "report", "import", "reference"]  # single posts are measured as a whole, never quoted as proof
TRENDY = r"tendance|trend|mont|viral|viraux|buzz|rising|grow|hausse|[ée]merg|en ce moment|right now|signal|\bhot\b"
UNSUPPORTED = {"tiktok_shop": r"tiktok shop", "tiktok": r"tiktok", "instagram": r"instagram|\binsta\b|reels"}


@dataclass
class Plan:
    intent: str
    sector: str | None
    trends: list[str]
    brands: list[str]
    steps: list[dict] = field(default_factory=list)
    categories: list[str] = field(default_factory=list)
    topic: str | None = None
    missing: list[str] = field(default_factory=list)  # platforms named in the question that have no data here


def understand(question: str, context_trend: str | None = None, context_category: str | None = None) -> Plan:
    q = question.lower()
    ents = extract(question)
    trends = [v for k, v in ents if k == "trend"]
    # "TikTok" in a question is usually the platform, not the brand; "TikTok Shop" is both a platform and a trend.
    missing = [p for p, pat in UNSUPPORTED.items() if re.search(pat, q) and not _has_data(p)]
    brands = [
        v
        for k, v in ents
        if k == "brand" and not (v in ("tiktok", "meta", "google") and re.search(r"\b(sur|on|via|from|de)\b", q))
    ]
    if context_trend and not trends:
        trends = [context_trend]
    topic = next((t for t, (pat, *_) in TOPICS.items() if re.search(pat, q)), None)
    cats = find(question, 2)
    if topic == "tiktok" and cats and not context_category:  # the platform is the place, not the subject
        cats = [c for c in cats if c not in ("social-apps", "shopping-apps")]
    if not cats and not context_category and topic not in ("gifts", "tiktok"):
        cats = [c for c, pat in ASKED if re.search(pat, q)][:2]
    if context_category in CATEGORIES:  # asked from a category page: that page comes first
        cats = list(dict.fromkeys([context_category, *cats]))[:2]
    elif not cats:
        cats = list(dict.fromkeys(OF_TREND[t] for t in trends if t in OF_TREND))[:2]
    sector = (
        CATEGORIES[cats[0]].sector if cats else next((s for s, pat in SECTOR_WORDS.items() if re.search(pat, q)), None)
    )
    intent = next((i for i, pat in INTENTS if re.search(pat, q)), "open")
    if len(trends) >= 2 and intent in ("compare", "open", "rising"):
        intent = "compare"
    elif len(trends) == 1:
        intent = "trend" if intent not in ("brand_gap",) else intent
    elif brands and intent == "open":
        intent = "brand"
    elif intent == "compare":
        intent = "open"
    return Plan(intent, sector, trends[:5], brands[:4], categories=cats, topic=topic, missing=missing)


def _has_data(platform: str) -> bool:
    metric = {"tiktok_shop": "ttshop_units", "tiktok": "tiktok_views"}.get(platform)
    return bool(metric and engine.last_day(metric))


def select(sector: str | None, intent: str, n: int = 6, cats: list[str] | None = None) -> list[str]:
    """Rank tracked trends for an intent. Uncertain verdicts are kept but ranked lower."""
    inside = {s["id"] for c in cats or [] for s in categories.subjects(CATEGORIES[c])}
    sc = [
        s
        for s in engine.scores().values()
        if (s["id"] in inside if inside else not sector or s["sector"] == sector) and s["velocity"] is not None
    ]
    conf = lambda s: 0.6 + 0.4 * s["confidence"] / 100  # noqa: E731
    if intent == "fading":
        pool = [s for s in sc if s["stage"] in ("buzz", "declining")]
        pool.sort(key=lambda s: s["velocity"])
    elif intent == "commercial":
        pool = [s for s in sc if s["market"] == "translating" and s["velocity"] >= 45]
        pool.sort(key=lambda s: -(s["commerce_growth"] or 0) * conf(s))
        pool = (
            pool[: n - 2]
            + sorted(
                (s for s in sc if s["market"] in ("interest_only", "present") and s["velocity"] > 60),
                key=lambda s: -s["velocity"],
            )[:2]
        )
    elif intent == "white_space":
        ids = [
            o["id"]
            for o in insights.opportunities()
            if (o["id"] in inside if inside else not sector or engine.scores()[o["id"]]["sector"] == sector)
        ]
        return ids[:n]
    else:
        pool = [s for s in sc if s["stage"] in insights.RISING] or sc
        pool.sort(key=lambda s: -s["velocity"] * conf(s))
    return [s["id"] for s in pool[:n]]


def _exposed(plan: Plan) -> list[dict]:
    """The brands asked about, or those with enough coverage to notice what is missing from it."""
    bs = insights.brands()
    if plan.brands:
        return [b for b in bs if b["id"] in plan.brands]
    bs = [b for b in bs if b["gap_reliable"] and b["gaps"] and (not plan.sector or b["sector"] == plan.sector)]
    return sorted(bs, key=lambda b: (b["rising"], -len(b["gaps"]), -b["articles"]))[:5]


def _now(ev: Evidence, plan: Plan, q: str, step) -> None:
    """Names of the moment, from dated rankings: of the categories asked about, else of the sector, else of everything."""
    cats = plan.categories
    if not cats and plan.topic:
        cats = TOPICS[plan.topic][2]
    elif not cats and plan.sector:
        cats = [c.id for c in CATEGORIES.values() if c.sector == plan.sector]
    elif not cats and re.search(TRENDY, q) and not plan.trends and plan.intent not in ("brand", "brand_gap"):
        cats = list(CATEGORIES)
    if cats:
        items = ev.now(cats, each=8 if len(cats) < 3 else 3 if len(cats) < 12 else 1)
        if plan.topic == "tiktok" and (t := ev.tiktok()):
            items.append(t)
        if items:
            step("now", ", ".join(dict.fromkeys(i.publisher for i in items)), len(items))


def gather(question: str, plan: Plan) -> Evidence:
    ev = Evidence()
    sc = engine.scores()

    def step(tool: str, detail: str, n: int) -> None:
        plan.steps.append({"tool": tool, "detail": detail, "count": n})

    chosen = plan.trends
    q = question.lower()
    # Without a sector, the fastest subjects of the whole catalogue only answer a question about trends.
    free = plan.sector or re.search(TRENDY, q) and not plan.topic
    if not chosen and free and plan.intent not in ("brand", "brand_gap"):
        # a question about people ("why", "how much", "where") needs studies more than a list of trends
        cats = plan.categories
        chosen = (
            select(plan.sector, plan.intent, cats=cats)
            if plan.intent != "open"
            else select(plan.sector, "rising", 3, cats)
            if plan.sector
            else []
        )
    if plan.intent == "brand_gap" and not chosen:
        exposed = _exposed(plan)
        count: dict[str, int] = {}
        for b in exposed:
            for t in b["gaps"]:
                count[t] = count.get(t, 0) + 1
        chosen = sorted(count, key=lambda t: (-count[t], -(sc[t]["velocity"] or 0)))[:4] or select(
            plan.sector, "rising", 4
        )
    for t in chosen:
        ev.trend(t, with_forecast=len(chosen) <= 4)
    if chosen:
        step("trends", ", ".join(sc[t]["name"] for t in chosen if t in sc), len(chosen))

    if plan.intent in ("brand", "brand_gap"):
        bs = _exposed(plan)
        for b in bs[:5]:
            ev.brand(b)
        step("brands", ", ".join(b["name"] for b in bs[:5]) or "0", len(bs[:5]))

    _now(ev, plan, q, step)

    # What young people say and do comes first: studies and surveys about them, then news about the trends named.
    docs = ev.docs(question, k=8 if not plan.trends else 5, audience=1)
    if plan.topic:
        _, words, _, days = TOPICS[plan.topic]
        since = (datetime.now(UTC) - timedelta(days=days)).date().isoformat()
        docs = (
            ev.docs(words, k=5, audience=1, since=since, rerank_query=question)
            + docs[: 4 if plan.topic == "gifts" else 6]
        )
    if chosen:
        names = " ".join(sc[t]["name"] for t in chosen[:4] if t in sc)
        since = (datetime.now(UTC) - timedelta(days=270)).date().isoformat()
        docs += ev.docs(f"{question} {names}", k=5 if plan.trends else 2, trends=chosen, since=since, kinds=WRITTEN)
    docs = list({d.id: d for d in docs}.values())
    for c in plan.categories:
        docs += ev.category(c, k=3 if len(plan.categories) == 1 else 2)
    docs = list({d.id: d for d in docs}.values())
    step("documents", f"{len({d.publisher for d in docs})} publishers", len(docs))

    sectors = [plan.sector] if plan.sector else list(dict.fromkeys(sc[t]["sector"] for t in chosen if t in sc))[:1]
    only = tuple(i for c in plan.categories for i in CATEGORIES[c].stats)
    stats = (
        ev.official("", limit=3, only=only)
        if only
        else [s for x in sectors if x and x != "apps" for s in ev.official(x, limit=3)]
    )
    if stats:
        step("official", ", ".join(dict.fromkeys(s.publisher for s in stats)), len(stats))
    return ev
