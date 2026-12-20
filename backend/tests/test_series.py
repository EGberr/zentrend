import numpy as np

from app.intelligence import series, stages


def test_weekly_uses_the_median_day_so_one_bot_spike_is_not_a_trend():
    days = np.arange(1, 29)
    v = np.full(28, 100.0)
    v[25] = 50_000
    assert series.weekly(days, v, 28).tolist() == [700.0] * 4


def test_weekly_marks_thin_weeks_as_missing_and_fill_interpolates():
    days = np.array([1, 2, 3, 4, 5, 6, 7, 8, 15, 16, 17, 18, 19, 20, 21])
    w = series.weekly(days, np.where(days > 10, 200.0, 100.0), 21)
    assert np.isnan(w[1])
    assert series.fill(w).tolist() == [700.0, 1050.0, 1400.0]


def test_change_compares_windows_and_needs_enough_history():
    w = np.r_[np.full(13, 100.0), np.full(13, 200.0)]
    assert abs(series.pct(series.change(w, 13, 13)) - 99) < 1.5
    assert series.change(w[:20], 13, 13) is None


def test_forecast_keeps_the_flat_guess_on_noise_and_reports_its_own_error():
    w = 1000 * np.exp(np.random.default_rng(1).normal(0, 0.1, 150))
    f = series.forecast(w)
    assert f["model"] == "flat" and f["skill"] == 0
    assert all(lo <= m <= hi for lo, m, hi in zip(f["low"], f["mid"], f["high"], strict=True))


def test_forecast_learns_a_real_season():
    t = np.arange(208)
    w = 1000 * np.exp(0.8 * np.sin(2 * np.pi * t / 52)) * np.exp(np.random.default_rng(2).normal(0, 0.02, 208))
    f = series.forecast(w)
    assert f["model"] == "seasonal" and f["skill"] > 0.15


def life(w, level=50.0, drift=0.0):
    return stages.lifecycle(stages.shape(np.asarray(w, float)), level, drift)[0]


def test_lifecycle_on_textbook_curves():
    flat = np.full(120, 10_000.0)
    assert life(flat, 80) == "mature"
    assert life(flat, 10) == "niche"
    assert life(np.r_[np.full(107, 2000), np.linspace(2200, 5000, 13)], 40) == "emerging"
    assert life(np.r_[np.full(107, 2000), np.linspace(2200, 5000, 13)], 90) == "growing"
    assert life(np.r_[np.full(107, 200), np.linspace(220, 500, 13)], 5) == "weak"
    assert life(np.linspace(40_000, 10_000, 120), 80) == "declining"
    assert life(np.r_[np.full(80, 500), np.full(10, 40_000), np.full(30, 3000)], 60) == "buzz"
    assert stages.lifecycle(None, 50)[0] == "unknown"


def test_one_week_of_news_on_an_old_subject_is_not_a_buzz():
    w = np.full(120, 10_000.0)
    w[90] = 120_000
    assert life(w, 80) == "mature"


def test_a_platform_wide_swing_is_not_a_trend():
    w = np.r_[np.full(107, 2000), np.full(13, 2600)]
    why = lambda drift: stages.lifecycle(stages.shape(w.astype(float)), 40, drift)[1]  # noqa: E731
    assert "rising_quarter" in why(0.0)
    assert "rising_quarter" not in why(float(np.log(1.3)))


def test_market_reading_never_calls_attention_a_sale():
    up, flat, none = (
        {"id": "listings", "growth": 0.5, "present": True},
        {"id": "listings", "growth": 0.0, "present": True},
        {"id": "listings", "growth": None, "present": False},
    )
    assert stages.market(0.4, [])[0] == "unmeasured"
    assert stages.market(0.4, [up])[0] == "translating"
    assert stages.market(0.4, [flat])[0] == "present"
    assert stages.market(0.4, [none])[0] == "interest_only"
    assert stages.market(-0.3, [up])[0] == "late"
    assert stages.market(0.0, [up], yoy=-0.6)[0] == "late"
