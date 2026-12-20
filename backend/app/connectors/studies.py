"""Full-text studies about young consumers: a short list of public pages, plus open-access papers.

Trade feeds only carry summaries. These are read whole, once a month, and only where robots.txt allows it. The text
stays in the local database; the product shows short passages and links to the original."""

from __future__ import annotations

import logging
import re
from pathlib import Path
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import trafilatura
from defusedxml import ElementTree as ET

from app import db
from app.config import settings
from app.connectors.base import Doc, Http, Progress, Result, SourceError, parse_date, store_docs

LIST = Path(__file__).resolve().parents[1] / "catalog" / "studies.txt"
MAX_TEXT = 40_000
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
YOUTH = (
    "generation z",
    "gen z",
    "generation alpha",
    "adolescents",
    "adolescent",
    "teen",
    "teens",
    "tweens",
    "young adults",
    "young women",
    "university students",
    "sephora kids",
    "young consumers",
    "college students",
)
PAPERS = {  # sector -> what the title must also name
    "beauty": (
        "skincare",
        "skin care",
        "makeup",
        "cosmetics",
        "sunscreen",
        "sun protection",
        "fragrance",
        "perfume",
        "beauty standards",
        "beauty trends",
        "beauty culture",
        "hair products",
    ),
    "fashion": (
        "fast fashion",
        "second-hand clothing",
        "secondhand clothing",
        "sustainable fashion",
        "clothing consumption",
        "sneakers",
    ),
    "food": ("food delivery", "plant-based", "bubble tea", "organic food"),
    "play": ("blind box", "collectibles", "merchandise"),
    "apps": ("social commerce", "online shopping", "impulse buying", "purchase intention", "live streaming"),
}  # only what is bought: health papers about screens or diets drowned the rest
NEWEST = 14  # papers kept per sector
OFF_TOPIC = re.compile(
    r"surgery|scoliosis|cortisol|\bHIV\b|vitamin D|deficien|protocol|correction to|prenatal|pregnan|rats|mice|disorder|suicid|disease|cancer survivors|nicotine|cigarette|procrastinat|dataset|clinical trial",
    re.I,
)


def listed() -> list[tuple[str, str, str, str]]:
    lines = (x.strip() for x in LIST.read_text().splitlines())
    return [tuple(p.strip() for p in x.split("|")) for x in lines if x and not x.startswith("#")]  # type: ignore[misc]


def page_doc(html: str, url: str, publisher: str, sector: str, lang: str) -> Doc | None:
    text = trafilatura.extract(html, include_comments=False, favor_precision=True) or ""
    if len(text) < 600:  # a paywall or a teaser is not a study
        return None
    meta = trafilatura.extract_metadata(html, extensive=False)
    title = re.sub(r"\s+[|·–-]\s+[^|·–-]{2,40}$", "", (meta and meta.title) or "").strip()
    when = parse_date(meta.date) if meta and meta.date else None
    if when and not "2015" < when < db.iso(db.today()):  # a guessed date: better none than a wrong one
        when = None
    last = trafilatura.extract_metadata(html, extensive=False, date_config={"original_date": False, "extensive_search": False, "max_date": db.iso(db.today())})  # fmt: skip
    updated = last and last.date
    return Doc(
        publisher,
        "report",
        url,
        title or publisher,
        text[:MAX_TEXT],
        when,
        lang,
        meta={"sector": sector, "study": True} | ({"updated": updated} if updated and updated != meta.date else {}),
    )


def paper_doc(xml: bytes, url: str, sector: str) -> Doc | None:
    """Abstract, results and discussion of a JATS article: methods and references only add noise to the search."""
    root = ET.fromstring(xml, forbid_dtd=False)
    flat = lambda el: re.sub(r"\s+", " ", "".join(el.itertext())).strip()  # noqa: E731
    title = next((flat(e) for e in root.iter("article-title")), "")
    parts = [flat(p) for a in root.iter("abstract") for p in a.iter("p")]
    for sec in (s for b in root.iter("body") for s in b.findall("sec")):
        head = flat(sec.find("title")) if sec.find("title") is not None else ""
        if re.search(r"method|material|ethic|funding|statistic|reference|limitation", head, re.I):
            continue
        parts += [flat(p) for p in sec.iter("p")]
    text = "\n".join(p for p in dict.fromkeys(parts) if len(p) > 60)
    date = next(
        (f"{d.findtext('year')}-{int(d.findtext('month') or 1):02d}-{int(d.findtext('day') or 1):02d}" for d in root.iter("pub-date") if d.findtext("year")), None
    )  # fmt: skip
    journal = next((flat(e) for e in root.iter("journal-title")), "PubMed Central")
    if len(text) < 600 or not title:
        return None
    return Doc(
        journal,
        "report",
        url,
        title,
        text[:MAX_TEXT],
        parse_date(date),
        "en",
        meta={"sector": sector, "study": True, "paper": True},
    )


def pdf_doc(raw: bytes, url: str, publisher: str, sector: str, lang: str) -> Doc | None:
    from io import BytesIO

    from pypdf import PdfReader
    from pypdf.errors import PyPdfError

    logging.getLogger("pypdf").setLevel(logging.ERROR)  # one warning per odd font otherwise

    try:
        r = PdfReader(BytesIO(raw))
        text = "\n".join(re.sub(r"[ \t]+", " ", p.extract_text() or "") for p in r.pages[:80])
    except (PyPdfError, ValueError):
        return None
    if len(text) < 600:  # slides exported as pictures
        return None
    name = re.sub(r"[-_]+", " ", url.rsplit("/", 1)[-1].split(".pdf")[0]).strip()
    title = (r.metadata and r.metadata.title or "").strip()
    title = (
        title
        if len(title) > 14 and "untitled" not in title.lower() and "." not in title[-6:]
        else name[:1].upper() + name[1:]
    )
    return Doc(publisher, "report", url, title, text[:MAX_TEXT], None, lang, meta={"sector": sector, "study": True})


class Robots:
    def __init__(self, http: Http) -> None:
        self.http, self.seen = http, {}

    def allow(self, url: str) -> bool:
        s = urlsplit(url)
        root = f"{s.scheme}://{s.netloc}"
        if root not in self.seen:
            rp = RobotFileParser()
            r = self.http.get(f"{root}/robots.txt", retries=1)
            rp.parse(r.text.splitlines() if r.status_code == 200 else [])
            self.seen[root] = rp
        return self.seen[root].can_fetch(settings.user_agent, url)


def run(http: Http, progress: Progress) -> Result:
    docs, skipped, robots = [], [], Robots(http)
    for url, publisher, sector, lang in listed():
        progress(publisher)
        try:
            d = None
            if robots.allow(url):
                r = http.get(url, retries=1)
                pdf = r.content[:5] == b"%PDF-"
                d = (
                    pdf_doc(r.content, url, publisher, sector, lang)
                    if pdf
                    else page_doc(r.text, url, publisher, sector, lang)
                )
        except SourceError:
            d = None
        docs.append(d) if d else skipped.append(publisher)
    title = lambda words: "(" + " OR ".join(f'"{w}"[Title]' for w in words) + ")"  # noqa: E731
    for sector, words in PAPERS.items():
        term = f"{title(YOUTH)} AND {title(words)} AND open access[filter] AND 2022:3000[pdat]"
        try:
            found = http.get(
                f"{EUTILS}/esearch.fcgi",
                {"db": "pmc", "term": term, "retmode": "json", "retmax": NEWEST, "sort": "relevance"},
                retries=1,
            ).json()
            ids = found["esearchresult"]["idlist"]
        except (SourceError, KeyError, ValueError):
            skipped.append("PubMed Central")
            continue
        for pmc in ids:
            progress(f"PMC{pmc}")
            try:
                r = http.get(f"{EUTILS}/efetch.fcgi", {"db": "pmc", "id": pmc, "retmode": "xml"}, retries=1)
                d = paper_doc(r.content, f"https://pmc.ncbi.nlm.nih.gov/articles/PMC{pmc}/", sector)
            except (SourceError, ET.ParseError):
                d = None
            if d and not OFF_TOPIC.search(d.title):
                docs.append(d)
    if not docs:
        raise SourceError("no study could be read")
    res = store_docs("studies", docs, refresh=True)
    res.message = f"{len(docs)} studies read in full" + (f" (unreadable: {', '.join(skipped)})" if skipped else "")
    return res
