"""Connectors that need a free account of your own. They make no request until their keys are set.

They follow each provider's public documentation and are covered by tests against recorded-shape responses;
they have not been run against the live services from this repository.
"""

from __future__ import annotations

import statistics
import time
from datetime import UTC, datetime, timedelta

from app import catalog, db
from app.config import settings
from app.connectors.base import Doc, Http, Progress, Result, SourceError, store_docs
from app.text import FATIGUE, INTENT, alias_pattern

YT = "https://www.googleapis.com/youtube/v3"


def run_youtube(http: Http, progress: Progress) -> Result:
    """Most-viewed videos of the last 30 days. A search costs 100 of the 10,000 daily units, so trends are rotated."""
    day = db.today()
    last = {
        r["entity"]: r["d"]
        for r in db.rows("SELECT entity, MAX(day) d FROM observation WHERE metric='yt_views' GROUP BY entity")
    }
    todo = sorted(catalog.trends(), key=lambda t: last.get(f"trend:{t['id']}", 0))[:90]
    since = (datetime.now(UTC) - timedelta(days=30)).strftime("%Y-%m-%dT00:00:00Z")
    res = Result()
    for t in todo:
        progress(t["name"])
        found = http.get(f"{YT}/search", {"key": settings.youtube_api_key, "part": "snippet", "type": "video", "order": "viewCount",
                                          "maxResults": 25, "q": t["query"], "publishedAfter": since}).json()  # fmt: skip
        pat = alias_pattern(t["aliases"])
        items = [
            i for i in found.get("items", []) if pat.search(i["snippet"]["title"] + " " + i["snippet"]["description"])
        ]
        if not items:
            res.added += db.observe([(f"trend:{t['id']}", "yt_views", "world", day, 0.0, "youtube")])
            continue
        stats = http.get(
            f"{YT}/videos",
            {"key": settings.youtube_api_key, "part": "statistics", "id": ",".join(i["id"]["videoId"] for i in items)},
        ).json()
        views = {v["id"]: int(v["statistics"].get("viewCount", 0)) for v in stats.get("items", [])}
        res.added += db.observe([(f"trend:{t['id']}", "yt_views", "world", day, float(sum(views.values())), "youtube")])
        top = sorted(items, key=lambda i: -views.get(i["id"]["videoId"], 0))[:3]
        store_docs("youtube", [Doc(f"YouTube · {i['snippet']['channelTitle']}", "social", f"https://www.youtube.com/watch?v={i['id']['videoId']}",
                   i["snippet"]["title"], i["snippet"]["description"], i["snippet"]["publishedAt"], engagement=views.get(i["id"]["videoId"], 0)) for i in top])  # fmt: skip
    res.message = f"{len(todo)} trends"
    return res


def run_reddit(http: Http, progress: Progress) -> Result:
    """Official Data API with application-only OAuth: posts of the last month, intent and fatigue."""
    r = http.client.post("https://www.reddit.com/api/v1/access_token", data={"grant_type": "client_credentials"},
                         auth=(settings.reddit_client_id, settings.reddit_client_secret))  # fmt: skip
    if r.status_code != 200:
        raise SourceError(f"Reddit refused the credentials (HTTP {r.status_code})")
    head = {"Authorization": f"Bearer {r.json()['access_token']}"}
    day, now, res = db.today(), time.time(), Result()
    for t in catalog.trends():
        progress(t["name"])
        d = http.get(
            "https://oauth.reddit.com/search",
            {"q": f'"{t["query"]}"', "sort": "new", "t": "month", "limit": 100, "raw_json": 1},
            headers=head,
        ).json()
        pat = alias_pattern(t["aliases"])
        posts = [p["data"] for p in d["data"]["children"]]
        ok = [p for p in posts if pat.search(p["title"] + " " + p.get("selftext", "")) and not p.get("over_18")]
        span = max((now - min((p["created_utc"] for p in posts), default=now)) / 86400, 1 / 24)
        texts = [p["title"] + " " + p.get("selftext", "") for p in ok]
        ent = f"trend:{t['id']}"
        res.added += db.observe(
            [(ent, "reddit_rate", "world", day, len(ok) / (span if len(posts) >= 100 else 30), "reddit")]
        )
        if ok:
            db.observe([(ent, "reddit_intent", "world", day, sum(bool(INTENT.search(x)) for x in texts) / len(ok), "reddit"),
                        (ent, "reddit_fatigue", "world", day, sum(bool(FATIGUE.search(x)) for x in texts) / len(ok), "reddit")])  # fmt: skip
        top = sorted(ok, key=lambda p: -p["score"])[:4]
        store_docs("reddit", [Doc(f"Reddit · r/{p['subreddit']}", "social", f"https://www.reddit.com{p['permalink']}", p["title"], p.get("selftext", "")[:2000],
                   datetime.fromtimestamp(p["created_utc"], UTC).isoformat(), engagement=p["score"]) for p in top])  # fmt: skip
    return res


def run_ebay(http: Http, progress: Progress) -> Result:
    """Browse API: live listings and median asking price. Supply and price, not sales."""
    r = http.client.post("https://api.ebay.com/identity/v1/oauth2/token", auth=(settings.ebay_client_id, settings.ebay_client_secret),
                         data={"grant_type": "client_credentials", "scope": "https://api.ebay.com/oauth/api_scope"})  # fmt: skip
    if r.status_code != 200:
        raise SourceError(f"eBay refused the credentials (HTTP {r.status_code})")
    token, day, res = r.json()["access_token"], db.today(), Result()
    for t in catalog.trends():
        if t["sector"] == "apps":
            continue
        progress(t["name"])
        for market, geo in (("EBAY_US", "us"), ("EBAY_FR", "fr")):
            d = http.get("https://api.ebay.com/buy/browse/v1/item_summary/search", {"q": t["query"], "limit": 100},
                         headers={"Authorization": f"Bearer {token}", "X-EBAY-C-MARKETPLACE-ID": market}).json()  # fmt: skip
            prices = [float(i["price"]["value"]) for i in d.get("itemSummaries", []) if "price" in i]
            pts = [(f"trend:{t['id']}", "ebay_listings", geo, day, float(d.get("total", 0)), "ebay")]
            if prices:
                pts.append((f"trend:{t['id']}", "ebay_price", geo, day, statistics.median(prices), "ebay"))
            res.added += db.observe(pts)
    return res
