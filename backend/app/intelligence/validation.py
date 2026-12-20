"""Does the detector work? Replay it month by month on past data and compare its calls with what happened next.

At each past date the rules only see data up to that date. The outcome is the trend's attention over the following
13 weeks, relative to the median of all trends. The base rate is the same test without any detector."""

from __future__ import annotations

import numpy as np

from app import db
from app.intelligence import engine, stages
from app.intelligence.series import change, forecast

STEP, AHEAD = 4, 13


def replay() -> dict:
    wk, end = engine.wiki_weekly()
    tot = {k: engine.total(v) for k, v in wk.items()}
    if end is None or not tot:
        return {}
    longest = max(len(w) for w in tot.values())
    rows = []
    for back in range(AHEAD, longest - 104, STEP):
        cut = {k: w[:-back] for k, w in tot.items() if len(w) > back + 12}
        shapes = {k: stages.shape(w) for k, w in cut.items()}
        shapes = {k: s for k, s in shapes.items() if s}
        if len(shapes) < 30:
            continue
        g = [s["g13_adj"] for s in shapes.values() if s["g13_adj"] is not None]
        drift = float(np.median(g)) if g else 0.0
        level = engine.rank_pct({k: s["level"] for k, s in shapes.items()})
        after = {}
        for k in shapes:
            full = tot[k][: len(tot[k]) - back + AHEAD]
            after[k] = change(full, AHEAD, 4)
        med = float(np.median([v for v in after.values() if v is not None]))
        for k, s in shapes.items():
            stage, _ = stages.lifecycle(s, level[k], drift)
            if after[k] is not None:
                rows.append((db.iso(end - 7 * back), k, stage, after[k] - med))
    if not rows:
        return {}
    res = np.array([r[3] for r in rows])
    base_up = float((res > 0.10).mean())
    by = {}
    for st in stages.LIFECYCLES:
        v = np.array([r[3] for r in rows if r[2] == st])
        if len(v):
            by[st] = {"calls": len(v), "up": round(100 * float((v > 0.10).mean()), 1), "down": round(100 * float((v < -0.10).mean()), 1),
                      "median": round(float(np.expm1(np.median(v)) * 100), 1)}  # fmt: skip
    fc = [f for f in (forecast(w) for w in tot.values()) if f]
    out = {
        "dates": len({r[0] for r in rows}), "calls": len(rows), "from": min(r[0] for r in rows), "to": max(r[0] for r in rows),
        "base_up": round(100 * base_up, 1), "base_down": round(100 * float((res < -0.10).mean()), 1), "stages": by,
        "forecast": {"series": len(fc), "better_than_flat": sum(f["model"] != "flat" for f in fc), "median_error": round(float(np.median([f["error_pct"] for f in fc])), 1),
                     "median_skill": round(float(np.median([f["skill"] for f in fc])) * 100, 1)} if fc else None,
        "at": db.now(),
    }  # fmt: skip
    db.kv_set("validation", out)
    return out


if __name__ == "__main__":
    import json

    print(json.dumps(replay(), indent=1))
