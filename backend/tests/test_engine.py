import numpy as np
from conftest import views

from app import db
from app.intelligence import alerts, engine, insights, validation


def test_scores_read_the_world_correctly(market):
    assert market["hojicha"]["stage"] in ("emerging", "weak") and market["hojicha"]["market"] == "translating"
    assert market["labubu"]["stage"] == "buzz"
    assert market["matcha"]["stage"] == "declining" and market["matcha"]["market"] == "late"
    assert market["hojicha"]["velocity"] > 65 > 35 > market["matcha"]["velocity"]
    for s in market.values():
        assert 0 <= s["confidence"] <= 100 and 0 <= s["popularity"] <= 100


def test_wikipedia_losing_readers_is_not_read_as_decline():
    end = db.today() - 1
    falling = np.linspace(1.0, 0.6, 120)
    views("matcha", 20_000 * falling, end=end)
    raw = engine.total(engine.wiki_weekly()[0]["matcha"])
    db.observe(
        ("basket:wikipedia", "wiki_total", "en", end - 840 + 1 + d, 1e8 * falling[d // 7], "wikimedia")
        for d in range(840)
    )
    fixed = engine.total(engine.wiki_weekly()[0]["matcha"])
    assert raw[-1] / raw[40] < 0.75
    assert 0.93 < fixed[-1] / fixed[40] < 1.07


def test_a_handful_of_views_is_not_a_curve():
    views("ube", np.r_[np.full(100, 7.0), np.full(20, 70.0)])
    engine.refresh()
    s = engine.scores()["ube"]
    assert s["stage"] == "unknown" and s["curve"] == {}


def test_opportunities_rank_measured_demand_and_skip_falling_subjects(market):
    ops = {o["id"]: o for o in insights.opportunities()}
    assert "hojicha" in ops and "matcha" not in ops and "labubu" not in ops
    assert all(0 <= o["score"] <= 100 for o in ops.values())


def test_links_need_real_co_mentions(market):
    pairs = {frozenset((x["a"], x["b"])) for x in insights.links()}
    assert frozenset(("trend:hojicha", "brand:starbucks")) in pairs
    assert frozenset(("trend:labubu", "brand:starbucks")) not in pairs


def test_replay_only_uses_the_past(market):
    v = validation.replay()
    assert v["calls"] > 0 and v["to"] < db.iso(db.today() - 80)


def test_alert_rules_fire_once_and_stage_changes_are_noticed(market):
    with db.tx() as con:
        con.execute(
            "INSERT INTO alert_rule(trend_id,metric,op,threshold,created_at) VALUES('hojicha','velocity','>=','60',?)",
            (db.now(),),
        )
        con.execute(
            "INSERT INTO score SELECT trend_id, day-1, 'mature', json_set(payload,'$.stage','mature') FROM score WHERE trend_id='hojicha'"
        )
    alerts.evaluate()
    alerts.evaluate()
    kinds = sorted(r["kind"] for r in db.rows("SELECT kind FROM alert_event WHERE trend_id='hojicha'"))
    assert kinds == ["rule", "stage"]
