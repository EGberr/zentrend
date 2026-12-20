"""Text utilities shared by every connector: cleaning, deduplication and entity extraction."""

from __future__ import annotations

import hashlib
import html
import re
from functools import lru_cache
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from app import catalog, db
from app.catalog.categories import CATEGORIES

TAG = re.compile(r"<(script|style)[^>]*>.*?</\1>|<[^>]+>", re.S | re.I)
WS = re.compile(r"[ \t\xa0]+")
TRACKING = re.compile(r"^(utm_|fbclid|gclid|mc_|ref$|source$|cmpid)")

YOUTH = re.compile(
    r"\bgen[- ]?z(?:ers?)?\b|\bgénération z\b|\bgeneration z\b|\bgen(?:eration)?[- ]alpha\b|\bzoomers?\b|\bteen(?:s|age|agers?)?\b|\btweens?\b|\badolescen\w+"
    r"|\byoung(?:er)? (?:adults?|consumers?|people|women|men|shoppers?|americans)\b|\buniversity students\b|\bjeunes\b|\b(?:1[2-9]|2[0-9])\s?(?:-|–|to|à|et)\s?(?:2[0-9]|30)[- ](?:ans|year)",
    re.I,
)
GENZ = re.compile(r"\bgen(?:eration)?[\s-]?z\b|\bzoomers?\b|génération z", re.I)


def clean_html(s: str) -> str:
    s = re.sub(r"</(p|div|li|h\d|br)>|<br\s*/?>", "\n", s or "", flags=re.I)
    s = html.unescape(TAG.sub(" ", s))
    s = WS.sub(" ", s)
    return re.sub(r"\s*\n\s*", "\n", s).strip()


def canonical_url(url: str) -> str:
    p = urlsplit(url.strip())
    q = [(k, v) for k, v in parse_qsl(p.query) if not TRACKING.match(k)]
    return urlunsplit(("https", p.netloc.lower().removeprefix("www."), p.path.rstrip("/"), urlencode(q), ""))


def simhash(text: str) -> int:
    """64-bit SimHash over word trigrams, stored as a signed integer for SQLite."""
    words = re.findall(r"\w+", text.lower())
    grams = {" ".join(words[i : i + 3]) for i in range(max(1, len(words) - 2))}
    bits = [0] * 64
    for g in grams:
        h = int.from_bytes(hashlib.blake2b(g.encode(), digest_size=8).digest(), "big")
        for i in range(64):
            bits[i] += 1 if h >> i & 1 else -1
    v = sum(1 << i for i, b in enumerate(bits) if b > 0)
    return v - (1 << 64) if v >= 1 << 63 else v


def hamming(a: int, b: int) -> int:
    return ((a ^ b) & (1 << 64) - 1).bit_count()


def alias_pattern(aliases: list[str]) -> re.Pattern[str]:
    """Whole-word match. Lower-case aliases ignore case; a capitalised alias must match as written."""
    parts = []
    for a in sorted(aliases, key=len, reverse=True):
        body = r"[\s-]+".join(re.escape(w) for w in re.split(r"[\s-]+", a))
        parts.append(f"(?i:{body})" if a == a.lower() else body)
    return re.compile(r"(?<![\w#])#?(?:" + "|".join(parts) + r")(?!\w)")


@lru_cache(maxsize=4)
def _gazetteer(_version: str) -> tuple[list, list]:
    return (
        [(t["id"], alias_pattern(t["aliases"])) for t in catalog.trends()],
        [(b["id"], alias_pattern(b["aliases"])) for b in catalog.brands()],
    )


def gazetteer() -> tuple[list, list]:
    r = db.one("SELECT (SELECT COUNT(*) FROM trend) || ':' || (SELECT COUNT(*) FROM brand) AS v")
    return _gazetteer(f"{db.settings.db_path}:{r['v']}")


def extract(text: str) -> dict[tuple[str, str], int]:
    """Structured entities in a text: trends, brands, categories and audience, with their counts."""
    out: dict[tuple[str, str], int] = {}
    tr, br = gazetteer()
    for kind, pats in (("trend", tr), ("brand", br)):
        for eid, pat in pats:
            if n := len(pat.findall(text)):
                out[(kind, eid)] = n
    for c in CATEGORIES.values():
        if n := len(c.pattern.findall(text)):
            out[("category", c.id)] = n
    if YOUTH.search(text):
        out[("audience", "genz" if GENZ.search(text) else "young")] = len(YOUTH.findall(text))
    return out


# ── consumer voice ───────────────────────────────────────────────────────────
INTENT = re.compile(
    r"\b(?:just (?:bought|ordered|got my)|i bought|i ordered|bought (?:a|an|some|my|the)|where (?:can|do|did) (?:i|you) (?:buy|get|find)|"
    r"want to (?:buy|try|get)|need to (?:buy|try|get)|gonna (?:buy|try|get)|going to (?:buy|order)|sold out|back in stock|restock(?:ed)?|"
    r"add(?:ed)? to (?:cart|my wish ?list)|on my wish ?list|worth (?:buying|the money|it\?)|recommend(?:ations?)? (?:for|a)|"
    r"j'ai (?:acheté|commandé)|je viens d'acheter|où acheter|envie d'acheter|je veux (?:acheter|tester|essayer)|rupture de stock|"
    r"gekauft|bestellt|wo (?:kann|bekomme) ich|comprar|comprado|compré|me compr[eé]|comprei|quiero probar|ho comprato|dove comprare)\b",
    re.I,
)  # fmt: skip
FATIGUE = re.compile(r"\b(?:overrated|overhyped|over ?hyped|sick of|tired of|enough with|make it stop|cringe|rip[- ]?off|scam|waste of money|landfill|surcoté|ras[- ]le[- ]bol|marre (?:de|du|des))\b", re.I)  # fmt: skip


@lru_cache(maxsize=1)
def _vader():
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

    return SentimentIntensityAnalyzer()


def sentiment(text: str) -> float:
    """English-only lexicon score in [-1, 1]. Callers must not use it on other languages."""
    return _vader().polarity_scores(text)["compound"]


def audience(title: str, text: str) -> int:
    """2 when a text is about young people, 1 when it mentions them, 0 otherwise."""
    n = len(YOUTH.findall(text))
    if YOUTH.search(title) or n >= 3 and n / max(len(text), 1) * 1000 >= 0.8:
        return 2
    return int(n > 0)
