"""Published RSS/Atom feeds: trade press, culture press and consultancies. Titles, summaries and links only
as syndicated by each publisher; the product always links back to the original."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from urllib.parse import urlsplit

from defusedxml import ElementTree as ET

from app import db
from app.connectors.base import Doc, Http, Progress, Result, SourceError, parse_date, store_docs

MAX_TEXT = 6000


@dataclass(frozen=True)
class Feed:
    publisher: str
    url: str
    kind: str = "press"
    pages: int = 1  # WordPress feeds expose their archive with ?paged=N (read once, on first run)
    lang: str = "en"


FEEDS = [
    Feed("McKinsey", "https://www.mckinsey.com/insights/rss", "report"),
    Feed("Mintel", "https://www.mintel.com/feed/", "report", 8),
    Feed("Pew Research Center", "https://www.pewresearch.org/feed/", "report", 2),
    Feed("YPulse", "https://www.ypulse.com/?s=beauty&feed=rss2", "report", 4),
    Feed("Attest", "https://www.askattest.com/?s=gen+z&feed=rss2", "report", 3),
    Feed("Superga Beauty", "https://supergabeauty.com/?s=gen+z&feed=rss2", pages=3, lang="fr"),
    Feed("Circana", "https://www.circana.com/feed", "report", 4),
    Feed("Retail Dive", "https://www.retaildive.com/feeds/news/"),
    Feed("Food Dive", "https://www.fooddive.com/feeds/news/"),
    Feed("Fashion Dive", "https://www.fashiondive.com/feeds/news/"),
    Feed("Glossy", "https://www.glossy.co/feed/", pages=10),
    Feed("Glossy · Gen Z", "https://www.glossy.co/?s=gen+z&feed=rss2", pages=10),
    Feed("Modern Retail", "https://www.modernretail.co/feed/", pages=10),
    Feed("Beauty Independent", "https://www.beautyindependent.com/feed/", pages=10),
    Feed("Cosmetics Business", "https://www.cosmeticsbusiness.com/rss"),
    Feed("WWD", "https://wwd.com/feed/", pages=10),
    Feed("BevNET", "https://www.bevnet.com/feed", pages=8),
    Feed("BeverageDaily", "https://www.beveragedaily.com/arc/outboundfeeds/rss/"),
    Feed("FoodNavigator-USA", "https://www.foodnavigator-usa.com/arc/outboundfeeds/rss/"),
    Feed("Hypebeast", "https://hypebeast.com/feed", pages=3),
    Feed("Highsnobiety", "https://www.highsnobiety.com/feed/"),
    Feed("Dazed", "https://www.dazeddigital.com/rss"),
    Feed("Vogue", "https://www.vogue.com/feed/rss"),
    Feed("Teen Vogue", "https://www.teenvogue.com/feed/rss"),
    Feed("Allure", "https://www.allure.com/feed/rss"),
    Feed("GQ", "https://www.gq.com/feed/rss"),
    Feed("Elle", "https://www.elle.com/rss/all.xml/"),
    Feed("Who What Wear", "https://www.whowhatwear.com/rss"),
    Feed("Refinery29", "https://www.refinery29.com/rss.xml"),
    Feed("Sneaker News", "https://sneakernews.com/feed/"),
    Feed("Bon Appétit", "https://www.bonappetit.com/feed/rss"),
    Feed("Eater", "https://www.eater.com/rss/index.xml"),
    Feed("The Guardian · Fashion", "https://www.theguardian.com/fashion/rss"),
    Feed("The Guardian · Food", "https://www.theguardian.com/food/rss"),
    Feed("The Verge", "https://www.theverge.com/rss/index.xml"),
    Feed("Engadget", "https://www.engadget.com/rss.xml"),
    Feed("TechCrunch", "https://techcrunch.com/feed/"),
]


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse(xml: bytes, feed: Feed) -> list[Doc]:
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as exc:
        raise SourceError(f"{feed.publisher}: invalid feed") from exc
    out = []
    for item in root.iter():
        if _local(item.tag) not in ("item", "entry"):
            continue
        f: dict[str, str] = {}
        for c in item:
            name = _local(c.tag)
            if name == "link":
                f.setdefault("link", c.get("href") or (c.text or ""))
            elif name in (
                "title",
                "description",
                "summary",
                "encoded",
                "content",
                "pubDate",
                "published",
                "updated",
                "date",
            ):
                f.setdefault(name, c.text or "")
        link = f.get("link", "").strip()
        if not urlsplit(link).scheme.startswith("http"):
            continue
        body = max((f.get(k, "") for k in ("encoded", "content", "description", "summary")), key=len)
        when = f.get("pubDate") or f.get("published") or f.get("date") or f.get("updated")
        out.append(
            Doc(feed.publisher, feed.kind, link, f.get("title", ""), body[: MAX_TEXT * 3], parse_date(when), feed.lang)
        )  # type: ignore[arg-type]
    for d in out:
        from app.text import clean_html

        d.text = clean_html(d.text)[:MAX_TEXT]
    return out


def run(http: Http, progress: Progress) -> Result:
    known = {r["publisher"] for r in db.rows("SELECT DISTINCT publisher FROM document WHERE source='feeds'")}
    res, down = Result(), []

    def fetch(feed: Feed) -> tuple[Feed, list[Doc] | None]:
        docs: list[Doc] = []
        for page in range(1, (feed.pages if feed.publisher not in known else 1) + 1):
            try:
                r = http.get(feed.url, {"paged": page} if page > 1 else None, retries=1)
                if r.status_code == 404:
                    raise SourceError("404")
                docs += parse(r.content, feed)
            except SourceError:
                if page == 1:
                    return feed, None
                break
        return feed, docs

    with ThreadPoolExecutor(6) as pool:
        for feed, docs in pool.map(fetch, FEEDS):
            progress(feed.publisher)
            if docs is None:
                down.append(feed.publisher)
                continue
            r = store_docs("feeds", docs)
            res.added += r.added
            res.duplicates += r.duplicates
    if len(down) == len(FEEDS):
        raise SourceError("no feed could be read")
    res.message = f"{len(FEEDS) - len(down)}/{len(FEEDS)} feeds" + (f" (down: {', '.join(down)})" if down else "")
    return res
