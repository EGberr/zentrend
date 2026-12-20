from datetime import UTC, date, datetime

import httpx
import pytest

from app import db
from app.config import settings
from app.connectors import CONNECTORS, SourceError, feeds, imports, keyed, wikimedia
from app.connectors.base import Doc, Http, store_docs
from app.intelligence import engine
from app.jobs import run_one


def doc(url, title="Matcha wins", text="Matcha lattes are everywhere this year according to several café owners " * 4):
    return Doc("X", "press", url, title, text, "2026-12-01T00:00:00+00:00")


def test_documents_are_deduplicated_by_url_then_by_content():
    r = store_docs(
        "feeds",
        [
            doc("https://a.org/x?utm_source=b"),
            doc("https://a.org/x"),
            doc("https://b.org/copy"),
            doc("https://c.org/y", "Ube", "Ube ice cream is purple and popular in Manila. " * 5),
        ],
    )
    assert (r.added, r.duplicates) == (2, 2)
    assert db.one("SELECT COUNT(*) n FROM document WHERE duplicate_of IS NOT NULL")["n"] == 1


def test_feed_markup_is_cleaned_and_entities_found():
    xml = b"""<rss version="2.0"><channel><item><title>Hojicha &amp; friends</title><link>https://p.org/1</link>
      <description>&lt;script&gt;alert(1)&lt;/script&gt;&lt;p&gt;Starbucks adds hojicha.&lt;/p&gt;</description><pubDate>Sat, 19 Dec 2026 10:00:00 GMT</pubDate></item></channel></rss>"""
    docs = feeds.parse(xml, feeds.Feed("P", "https://p.org/rss"))
    store_docs("feeds", docs)
    d = db.one("SELECT * FROM document")
    assert "alert" not in d["text"] and "<" not in d["text"]
    assert {(m["type"], m["value"]) for m in db.rows("SELECT type, value FROM mention")} >= {
        ("trend", "hojicha"),
        ("brand", "starbucks"),
    }


def test_xml_bombs_are_refused():
    bomb = b'<!DOCTYPE x [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;">]><rss><channel><item><title>&b;</title></item></channel></rss>'
    with pytest.raises(Exception):  # noqa: B017
        feeds.parse(bomb, feeds.Feed("P", "https://p.org/rss"))


def test_rate_limits_are_retried_then_reported(web):
    n = {"x": 0}

    def busy(_):
        n["x"] += 1
        return httpx.Response(429 if n["x"] < 3 else 200, json={"ok": 1}, headers={"retry-after": "1"})

    assert web({"api": busy}).get("https://s.org/api").json() == {"ok": 1}
    with pytest.raises(SourceError, match="429"):
        web({"api": lambda _: httpx.Response(429)}).get("https://s.org/api")


def test_a_broken_source_is_recorded_and_does_not_raise(web):
    r = run_one("eurostat", http=web({"": lambda _: httpx.Response(500)}))
    assert r["status"] == "error"
    assert db.one("SELECT status FROM run")["status"] == "error"


def test_renamed_article_keeps_its_past(web):
    end = date.fromordinal(db.today() - 1)
    moved = date.fromordinal(end.toordinal() - 60)
    ent = "trend:matcha"
    db.observe(
        (ent, "wiki_views", "en", end.toordinal() - i, 3.0 if i >= 60 else 500.0, "wikimedia") for i in range(400)
    )
    title = next(t for t in wikimedia.catalog.trends() if t["id"] == "matcha")["wiki"]["en"]
    old = {
        "items": [
            {"timestamp": f"{date.fromordinal(moved.toordinal() - i):%Y%m%d}00", "views": 480} for i in range(1, 300)
        ]
    }
    api = {
        "query": {
            "pages": {
                "1": {
                    "revisions": [
                        {
                            "timestamp": f"{moved}T10:00:00Z",
                            "comment": f"A moved page [[Old tea]] to [[{title}]]: common name",
                        }
                    ]
                }
            }
        }
    }
    assert wikimedia.renames(web({"w/api.php": api, "Old_tea": old}), end) == 299
    assert (
        db.one("SELECT value FROM observation WHERE entity=? AND day=?", (ent, moved.toordinal() - 100))["value"] == 480
    )
    assert wikimedia.renames(web({}), end) == 0  # asked once


def test_redirects_and_newborn_articles_do_not_pass_for_trends(web):
    end = date.fromordinal(db.today() - 1)
    for t in ("matcha", "hojicha"):
        db.observe(
            (f"trend:{t}", "wiki_views", "en", end.toordinal() - i, 5.0 if i >= 40 else 90.0, "wikimedia")
            for i in range(400)
        )
    titles = {t["id"]: t["wiki"]["en"] for t in wikimedia.catalog.trends() if t["id"] in ("matcha", "hojicha")}
    born = date.fromordinal(end.toordinal() - 40)

    def api(req):
        title = req.url.params["titles"]
        if title == titles["matcha"]:
            page = {"redirect": "", "revisions": []}
        elif title == titles["hojicha"]:
            page = {
                "revisions": [
                    {"timestamp": f"{born}T09:00:00Z", "comment": "split", "size": 5000},
                    {"timestamp": "2019-01-01T09:00:00Z", "comment": "", "size": 48},
                ]
            }
        else:
            page = {"revisions": []}
        return {"query": {"pages": {"1": page}}}

    wikimedia.renames(web({"w/api.php": api}), end)
    weekly = engine.wiki_weekly()[0]
    assert "matcha" not in weekly
    assert len(weekly["hojicha"]["en"]) <= 6


def test_google_trends_export():
    raw = (
        "Catégorie : Toutes\n\nSemaine,matcha: (France),hojicha: (France)\n2026-11-29,80,<1\n2026-12-06,90,12\n".encode(
            "utf-8-sig"
        )
    )
    r = imports.import_series(raw, "google_trends")
    assert r.added == 4
    assert (
        db.one("SELECT value FROM observation WHERE entity='trend:hojicha' AND geo='france' ORDER BY day")["value"]
        == 0.5
    )


def test_long_csv_and_unknown_labels():
    r = imports.import_series(
        b"trend;date;value;geo\nMatcha;2026-12-01;1.2K;FR\nUnknown thing;2026-12-01;5;FR\n", "tiktok_shop"
    )
    assert r.added == 1 and "Unknown thing" in r.message
    with pytest.raises(SourceError):
        imports.import_series(b"a,b\n1,2\n", "google_trends")


def test_study_import_is_searchable_and_bad_files_are_refused():
    r = imports.import_document(
        ("Hojicha demand among students grew. " * 20).encode(), "../../etc/hojicha_study.md", "Euromonitor"
    )
    assert r.added == 1 and db.one("SELECT title FROM document")["title"] == "hojicha study"
    for name, raw in (("x.pdf", b"not a pdf"), ("x.exe", b"MZ")):
        with pytest.raises(SourceError):
            imports.import_document(raw, name, "")


def test_keyed_connectors_make_no_call_without_keys():
    assert {CONNECTORS[k].status for k in ("youtube", "reddit", "ebay")} == {"needs_key"}
    with pytest.raises(SourceError):
        run_one("youtube", http=Http(httpx.MockTransport(lambda _: pytest.fail("network call without a key"))))


def test_youtube(web, monkeypatch):
    monkeypatch.setattr(settings, "youtube_api_key", "k")
    mine = [t for t in keyed.catalog.trends() if t["id"] == "matcha"]  # a run only covers 90 subjects
    monkeypatch.setattr(keyed.catalog, "trends", lambda: mine)
    item = {
        "id": {"videoId": "v1"},
        "snippet": {
            "title": "Best matcha",
            "description": "matcha",
            "publishedAt": "2026-12-01T00:00:00Z",
            "channelTitle": "C",
        },
    }
    h = web(
        {
            "youtube/v3/search": {"items": [item]},
            "youtube/v3/videos": {"items": [{"id": "v1", "statistics": {"viewCount": "1234"}}]},
        }
    )
    keyed.run_youtube(h, lambda _: None)
    assert db.one("SELECT value FROM observation WHERE entity='trend:matcha' AND metric='yt_views'")["value"] == 1234


def test_reddit(web, monkeypatch):
    now = datetime.now(UTC).timestamp()
    post = {
        "title": "I bought matcha again",
        "selftext": "",
        "created_utc": now - 3600,
        "score": 9,
        "subreddit": "tea",
        "permalink": "/r/tea/1",
    }
    h = web(
        {"access_token": {"access_token": "t"}, "oauth.reddit.com/search": {"data": {"children": [{"data": post}]}}}
    )
    keyed.run_reddit(h, lambda _: None)
    assert db.one("SELECT value FROM observation WHERE entity='trend:matcha' AND metric='reddit_intent'")["value"] == 1
    with pytest.raises(SourceError, match="401"):
        keyed.run_reddit(web({"access_token": lambda _: httpx.Response(401)}), lambda _: None)


def test_ebay(web, monkeypatch):
    h = web(
        {
            "oauth2/token": {"access_token": "t"},
            "item_summary/search": {
                "total": 321,
                "itemSummaries": [{"price": {"value": "10"}}, {"price": {"value": "30"}}],
            },
        }
    )
    keyed.run_ebay(h, lambda _: None)
    assert (
        db.one("SELECT value FROM observation WHERE entity='trend:matcha' AND metric='ebay_price' AND geo='fr'")[
            "value"
        ]
        == 20
    )


@pytest.mark.parametrize(
    "description",
    ["American victim and beauty pageant contestant", "American beauty pageant winner (1956–2006)", "beauty contest", "Upper house of a bicameral legislature",
     "national beauty pageant in France, started in 1920", "Piece of furniture used as a place to sleep or relax"],
)  # fmt: skip
def test_discovery_never_presents_people_or_events_as_products(description):
    from app.connectors.discovery import classify

    assert classify(description) is None


def test_discovery_keeps_consumer_subjects():
    from app.connectors.discovery import classify

    assert classify("Japanese roasted green tea") == "food"
    assert classify("plush toy brand") == "play"
