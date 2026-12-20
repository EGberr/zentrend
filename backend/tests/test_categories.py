"""The purchase categories, the studies behind them, and the way texts are cut for the search."""

import pytest
from fastapi.testclient import TestClient

from app import catalog, db
from app.catalog.categories import CATEGORIES, OF_TREND, find
from app.connectors import studies
from app.intelligence import categories
from app.main import app
from app.rag import index

YOUNG = "A survey on how young people shop. 57% of Gen Z bought second-hand clothes online this year, against 41% of all adults. The rest of the text says nothing precise."


def store(text: str, title: str = "How Gen Z shops", source: str = "studies") -> int:
    with db.tx() as con:
        cur = con.execute(
            "INSERT INTO document(source, publisher, kind, url, title, text, published_at, lang, simhash, meta, audience, fetched_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                source,
                "Test Institute",
                "report",
                f"https://example.org/{hash(text)}",
                title,
                text,
                "2026-03-01",
                "en",
                hash(text) >> 8,
                "{}",
                2,
                "2026-03-02",
            ),
        )
        index.add_chunks(con, cur.lastrowid, title, text)
    categories.clear()
    return cur.lastrowid


def test_the_catalogue_covers_fifty_categories_and_points_to_real_subjects():
    known = {t["id"] for t in catalog.trends()}
    assert len(CATEGORIES) >= 50
    assert not [t for t in OF_TREND if t not in known]
    for c in CATEGORIES.values():
        assert c.en and c.fr and c.words, c.id


@pytest.mark.parametrize(
    ("q", "cid"),
    [
        ("Où la Gen Z achète-t-elle ses vêtements de seconde main ?", "secondhand"),
        ("What do young people spend on skincare?", "skincare"),
        ("Les jeunes boivent-ils encore de l'alcool ?", "alcohol"),
        ("Do teens still buy vinyl?", "music"),
    ],
)
def test_a_question_finds_its_category(q, cid):
    assert cid in find(q)


def test_the_figure_kept_is_the_one_about_young_people():
    assert categories.big_number("41% of adults and 57% of Gen Z buy second-hand.")["label"] == "57%"
    assert categories.big_number("Fifty-seven percent of Gen Z buy second-hand.")["label"] == "57%"
    assert categories.big_number("Gen Z likes second-hand.") is None


def test_figures_are_quoted_as_written_with_their_source():
    store(YOUNG)
    f = categories.figures("secondhand")[0]
    assert f["text"] in YOUNG and f["label"] == "57%" and f["publisher"] == "Test Institute" and f["url"]


def test_a_headline_disappears_when_its_source_is_not_collected():
    assert categories.headline("secondhand") is None
    store("In this report, 57.4 percent of Gen Z respondents bought secondhand or resale online over the past year.")
    assert categories.headline("secondhand")["label"] == "57%"


def test_passages_are_short_lose_nothing_and_come_back_with_their_neighbours():
    text = " ".join(f"Sentence number {i} says something about what young people buy in shops." for i in range(40))
    parts = index.split(text)
    assert max(map(len, parts)) <= index.MAX_CHARS
    assert " ".join(parts) == text
    doc = store(text)
    assert index.widen(doc, 2) == "\n".join(parts[1:4])


def test_a_teaser_is_not_a_study():
    assert (
        studies.page_doc(
            "<html><body><p>Subscribe to read.</p></body></html>", "https://example.org", "X", "beauty", "en"
        )
        is None
    )


def test_the_list_of_studies_is_well_formed():
    rows = studies.listed()
    assert len(rows) > 100 and all(len(r) == 4 for r in rows)
    urls = [next(x for x in r if x.startswith("http")) for r in rows]
    assert len(urls) == len(set(urls))


def test_category_pages_and_shops(market):
    with TestClient(app) as c:
        d = c.get("/api/overview").json()
        assert len(d["categories"]) == len(CATEGORIES) and "shops" in d
        one = c.get("/api/categories/skincare").json()
        assert {"figures", "shops", "official", "documents", "brands", "subjects"} <= one.keys()
        assert c.get("/api/categories/nope").status_code == 404
