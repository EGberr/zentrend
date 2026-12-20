"""Classification rules. Two independent questions are never merged:

- lifecycle: where is the attention curve?   weak · emerging · growing · mature · niche · buzz · declining · unknown
- market:    does attention come with commercial evidence?   translating · late · present · interest_only · unmeasured

Every verdict carries the list of facts that produced it.
"""

from __future__ import annotations

import numpy as np

from app.intelligence.series import change, noise, pct, seasonal_factor, smooth

LIFECYCLES = ("weak", "emerging", "growing", "mature", "niche", "buzz", "declining", "unknown")
MARKETS = ("translating", "late", "present", "interest_only", "unmeasured")


def shape(w: np.ndarray) -> dict | None:
    """Describe a weekly attention curve. None under 12 weeks of data."""
    if len(w) < 12:
        return None
    s = smooth(w, 4)
    peak_i = int(np.argmax(s[3:]) + 3)
    peak = float(s[peak_i])
    above = np.flatnonzero(s >= 0.5 * peak)
    # contiguous stretch around the peak that stays above half of it
    lo = hi = peak_i
    inside = set(above.tolist())
    while lo - 1 in inside:
        lo -= 1
    while hi + 1 in inside:
        hi += 1
    g4, g13 = change(w, 4, 4), change(w, 13, 13)
    yoy = change(w, 13, 13, gap=39) if len(w) >= 65 else None
    season4, season13 = seasonal_factor(w, 4, 4), seasonal_factor(w, 13, 13)
    # half of last year's move at the same dates, capped: a past craze is not a season
    adj = lambda g, s_: None if g is None else g - 0.5 * float(np.clip(s_ or 0.0, -0.35, 0.35))  # noqa: E731
    prev13 = change(w[:-13], 13, 13) if len(w) >= 39 else None
    z = (adj(g4, season4) or 0.0) / (noise(w) * np.sqrt(0.5))
    half = s[0] if len(s) else 0
    before = s[max(3, lo - 39) : max(3, lo - 3)]
    return {
        "weeks": len(w),
        "level": float(w[-4:].mean()),
        "peak": peak,
        "position": float(s[-1] / max(peak, 1)),
        "since_peak": len(s) - 1 - peak_i,
        "half_width": hi - lo + 1,
        "lift": float(peak / max(np.median(before), 1))
        if len(before) >= 8
        else None,  # peak against the usual level before it
        "g4": g4,
        "g13": g13,
        "g4_adj": adj(g4, season4),
        "g13_adj": adj(g13, season13),
        "yoy": yoy,
        "acceleration": None if g13 is None or prev13 is None else g13 - prev13,
        "z": float(z),
        "from_zero": bool(half < 0.1 * peak),
    }


def lifecycle(sh: dict | None, level_pct: float, market_drift: float = 0.0) -> tuple[str, list[str]]:
    """`level_pct`: rank of the attention level among tracked trends (0-100).
    `market_drift`: median 13-week change of all trends, removed so a platform-wide swing is not a trend."""
    if sh is None:
        return "unknown", ["under_12_weeks"]
    g13 = (sh["g13_adj"] or 0.0) - market_drift
    g4, yoy, pos = sh["g4_adj"] or 0.0, sh["yoy"], sh["position"]
    y = yoy if yoy is not None else g13
    why: list[str] = []
    # a craze: more than one viral week (the 4-week smoothing spreads one week over four) above half of the peak, at least three times the usual level, within eighteen months
    craze = 6 <= sh["half_width"] <= 30 and (sh["lift"] is None or sh["lift"] >= 3) and 8 <= sh["since_peak"] <= 78
    if craze and pos < 0.45 and g13 < 0.15:
        return "buzz", ["short_peak", "fell_below_half"]
    if y < -0.22 and g13 < 0.10:
        return "declining", ["below_last_year"]
    rising = g13 > 0.10 and (yoy is None or yoy > 0.05)
    strong = y > 0.30 or g13 > 0.30
    if rising and strong and (sh["weeks"] < 78 or sh["from_zero"] or level_pct < 60):
        why = ["rising_quarter"] + (["above_last_year"] if yoy is not None and yoy > 0.05 else [])
        if level_pct < 25:
            return "weak", [*why, "still_small"]
        return "emerging", [*why, "new_subject" if sh["weeks"] < 78 or sh["from_zero"] else "still_small"]
    if rising or (yoy is not None and yoy > 0.18 and g13 > -0.10):
        return "growing", ["rising_quarter" if rising else "above_last_year"]
    if level_pct < 25 and g4 > 0.15 and sh["z"] > 1.5 and g13 > -0.05:
        return "weak", ["recent_jump", "still_small"]
    return ("niche", ["stable", "small_audience"]) if level_pct < 30 else ("mature", ["stable", "large_audience"])


def market(attention: float | None, commerce: list[dict], yoy: float | None = None) -> tuple[str, list[str]]:
    """`commerce`: measured commercial signals, each {id, growth (log or None), present, n}."""
    if not commerce:
        return "unmeasured", []
    up = [c["id"] for c in commerce if c["growth"] is not None and c["growth"] > 0.10]
    if up:
        fading = (attention is not None and attention <= -0.05) or (yoy is not None and yoy < -0.22)
        return ("late" if fading else "translating"), up  # supply growing into a shrinking audience is a warning
    present = [c["id"] for c in commerce if c["present"]]
    if present:
        return "present", present
    return "interest_only", [c["id"] for c in commerce]


def describe(sh: dict | None) -> dict:
    if sh is None:
        return {}
    r = lambda v: None if v is None else round(pct(v), 1)  # noqa: E731
    return {
        "weeks": sh["weeks"], "level": round(sh["level"]), "position": round(sh["position"] * 100), "lift": None if sh["lift"] is None else round(sh["lift"], 1), "since_peak": sh["since_peak"],
        "half_width": sh["half_width"], "g4": r(sh["g4"]), "g13": r(sh["g13"]), "g13_adj": r(sh["g13_adj"]), "yoy": r(sh["yoy"]),
        "acceleration": r(sh["acceleration"]), "z": round(sh["z"], 2),
    }  # fmt: skip
