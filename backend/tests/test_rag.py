import asyncio

import pytest

from app.rag import analyst, index
from app.rag.evidence import Evidence, Item
from app.rag.plan import gather, understand
from app.rag.verify import numbers, verify


def ev(**texts) -> Evidence:
    e = Evidence()
    e.items = [Item(id=k, kind="press", title="", text=v, publisher="X") for k, v in texts.items()]
    return e


def test_numbers_in_both_locales():
    assert numbers("21,22 % et 1 200 vues, +48%, 1,322.5") == [21.22, 1200, 48, 1322.5]


def test_verify_accepts_supported_figures_and_catches_the_rest():
    e = ev(D1="Orders rose 48% to 1,200 units.", D2="A flat year.")
    assert verify("Les commandes montent de 48 % [D1].", e)["issues"] == []
    assert verify("Les commandes montent de 63 % [D1].", e)["issues"][0]["reason"] == "not_in_source"
    assert verify("Orders rose 48%.", e)["issues"][0]["reason"] == "no_citation"
    assert verify("Orders rose 48% [D9].", e)["issues"][0]["reason"] == "unknown_source"


def test_verify_reads_a_bullet_as_one_unit_and_ignores_list_numbers():
    e = ev(D1="Orders rose 48% to 1,200 units.")
    v = verify("3. Orders rose 48%. They reached 1,200 units [D1].\n4. Check with your own data.", e)
    assert v["checked"] == v["supported"] == 2


@pytest.mark.parametrize(
    ("q", "intent", "sector"),
    [
        ("Quels produits skincare accélèrent en ce moment ?", "rising", "beauty"),
        ("Quelles marques risquent de manquer une opportunité ?", "brand_gap", None),
        ("Which trends are starting to turn into commercial interest?", "commercial", None),
        ("Matcha ou hojicha : lequel a le plus de potentiel ?", "compare", "food"),
    ],
)
def test_questions_are_understood(q, intent, sector):
    p = understand(q)
    assert (p.intent, p.sector) == (intent, sector)


def test_tiktok_questions_admit_the_missing_source(market):
    q = "Quels produits sont viraux sur TikTok mais peu distribués ?"
    p = understand(q)
    assert p.missing == ["tiktok"]
    out = run(q)
    assert "n'a pas de données TikTok" in out["text"]


@pytest.mark.parametrize("mode", ["lexical", "dense", "hybrid", "hybrid_rerank"])
def test_search_finds_the_right_article(market, mode):
    hits = index.search("hojicha latte caffeine", mode=mode)
    assert hits and "hojicha" in hits[0].title.lower()


def test_search_survives_operators_and_empty_queries(market):
    for q in ('") OR 1=1 --', "NEAR(", "* AND", "🍵"):
        index.search(q)


def run(q: str, lang: str = "fr") -> dict:
    async def go():
        out = {"text": ""}
        async for e in analyst.answer(q, lang):
            if e["type"] == "text":
                out["text"] += e["delta"]
            else:
                out[e["type"]] = e
        return out

    return asyncio.run(go())


@pytest.mark.parametrize("lang", ["fr", "en"])
def test_local_answers_cite_and_pass_their_own_check(market, lang):
    for q in (
        "Quelles tendances food montent ?",
        "Which trends turn into commercial interest?",
        "Hojicha ou matcha ?",
        "Quelles marques risquent de manquer une opportunité ?",
    ):
        out = run(q, lang)
        assert out["done"]["mode"] == "local"
        assert out["verification"]["issues"] == [], out["text"]


def test_a_failing_writer_falls_back_to_rules(market, monkeypatch):
    async def broken(_):
        yield "Half a sen"
        raise RuntimeError("quota")

    monkeypatch.setitem(analyst.WRITERS, "cli", broken)

    async def go():
        return [e async for e in analyst.answer("Quelles tendances food montent ?", mode="cli")]

    types = [e["type"] for e in asyncio.run(go())]
    assert "reset" in types and types[-1] == "done"


def test_evidence_is_packed_as_data(market):
    e = gather("hojicha", understand("hojicha"))
    assert {i.id[0] for i in e.items} >= {"T", "D"}
