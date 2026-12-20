"""What is current: the dated rankings, the charts of the day, and how the analyst uses them."""

from datetime import date, timedelta

import pytest

from app import catalog, db
from app.catalog.categories import CATEGORIES
from app.connectors import commerce, discovery
from app.connectors.base import Doc, store_docs
from app.intelligence import categories, now
from app.rag.evidence import Evidence
from app.rag.plan import understand
from app.rag.verify import spelled, verify

WORDS = "delivered the biggest video game launch in US history"
URL = "https://example.org/best-sellers"


def ranking(days_old: int, text: str = f"Grand Theft Auto VI {WORDS}, Circana said. " * 2) -> None:
    day = (date.today() - timedelta(days=days_old)).isoformat()
    store_docs(
        "studies", [Doc(publisher="Circana", kind="report", url=URL, title="Best sellers", text=text, published_at=day)]
    )
    now.clear()


def test_the_list_is_complete_and_points_to_real_subjects():
    known = {f"trend:{t['id']}" for t in catalog.trends()} | {f"brand:{b['id']}" for b in catalog.brands()}
    rows = now.entries()
    assert len(rows) > 100
    for e in rows:
        assert e["category"] in CATEGORIES and e["who"] in ("teens", "young", "all") and e["en"] and e["fr"], e
        assert not e["link"] or e["link"] in known, e
        assert len(e["fr"]) <= 90, e  # one line on a card


def test_a_name_shows_while_its_source_is_recent():
    assert now.lists("video-games") == []
    ranking(5)
    row = now.lists("video-games")[0]
    assert (row["name"], row["publisher"], row["link"]) == ("Grand Theft Auto VI", "Circana", "trend:gta-6")
    assert now.about("trend:gta-6") == [row]


def test_an_old_ranking_is_not_current():
    ranking(now.FRESH + 10)
    assert now.lists("video-games") == []


def test_a_rewritten_page_replaces_the_old_text():
    page = dict(publisher="X", kind="report", url=URL, title="Best sellers", published_at="2026-03-01")
    store_docs("studies", [Doc(**page, text="The old version of this page, about another product. " * 4)], refresh=True)
    store_docs("studies", [Doc(**page, text="The new version of this page names the winner. " * 4)], refresh=True)
    docs = db.rows("SELECT text FROM document WHERE url=?", (URL,))
    assert len(docs) == 1 and "new version" in docs[0]["text"]


def test_charts_of_the_day_disappear_when_they_are_old_or_too_short():
    rows = [{"name": f"Song {i}", "by": "Artist", "url": f"https://e.org/{i}"} for i in range(10)]
    keep = lambda day, n: db.kv_set("apple_charts", {"day": day.isoformat(), "charts": {"music": {"fr": rows[:n]}}})  # noqa: E731
    keep(date.today(), 10)
    assert now.live("music")["countries"]["fr"][0]["name"] == "Song 0"
    keep(date.today(), 3)
    assert now.live("music") is None
    keep(date.today() - timedelta(days=30), 10)
    assert now.live("music") is None


def test_apple_charts_are_read_and_old_ranks_are_kept_on_one_scale(web):
    app = next(a for t in catalog.trends() for a in t["apps"])
    feed = {"feed": {"results": [{"id": app, "name": "App", "artistName": "Maker", "url": "https://e.org"}]}}
    res = commerce.run_appstore(web({"rss.marketingtools.apple.com": feed}), lambda m: None)
    assert res.message.startswith(f"{len(commerce.STORES)} markets")
    best = db.one("SELECT MAX(value) v FROM observation WHERE metric='app_chart'")["v"]
    assert best == 100  # first place
    assert db.kv_get("apple_charts")["charts"]["apps"]["fr"][0]["by"] == "Maker"


@pytest.mark.parametrize(
    ("description", "expected"),
    [
        ("2026 video game", "video-games"),
        ("American television series", "video-streaming"),
        ("2025 novel by an American author", "books"),
        ("American film actress", None),
        ("video game developer", None),
    ],
)
def test_only_works_enter_the_most_read_lists(description, expected):
    assert discovery.culture(description) == expected


@pytest.mark.parametrize(
    ("question", "topic"),
    [
        ("Quels cadeaux la Gen Z veut pour Noël ?", "gifts"),
        ("Combien dépense un jeune Français par mois ?", "spending"),
        ("Quel réseau social la Gen Z utilise le plus ?", "social"),
        ("Which social network does Gen Z use most?", "social"),
    ],
)
def test_broad_questions_get_their_own_search(question, topic):
    assert understand(question).topic == topic


def test_the_question_about_games_is_answered_with_current_games():
    ranking(5)
    items = Evidence().now(understand("À quoi joue la Gen Z en ce moment ?").categories)
    assert "Grand Theft Auto VI" in items[0].text and items[0].date


def test_every_category_proposes_three_questions_in_both_languages():
    asked = categories._questions()
    assert set(asked) == set(CATEGORIES)
    for cid, q in asked.items():
        for lang in ("fr", "en"):
            assert len(q[lang]) == 3 and all(x.endswith("?") and len(x) < 80 for x in q[lang]), cid


def test_numbers_in_words_count_as_the_figure():
    assert spelled("Fifty-seven percent, six in 10, and Twenty more") == [57, 6, 20]
    ev = Evidence()
    ev._add("D", "x", kind="report", title="Study", text="Fifty-seven percent of Gen Z bought a blind box.")
    assert not verify("57 % de la Gen Z en a acheté une [D1].", ev)["issues"]
    assert verify("67 % de la Gen Z en a acheté une [D1].", ev)["issues"]
    assert not verify("**À faire :** testez une gamme à moins de 20 $.", ev)["issues"]
