"""Alerts: stage changes on every trend, plus the thresholds the user sets."""

from __future__ import annotations

import json

from app import db
from app.intelligence import engine

METRICS = {
    "velocity": lambda s: s["velocity"],
    "popularity": lambda s: s["popularity"],
    "confidence": lambda s: s["confidence"],
    "g13": lambda s: s["curve"].get("g13"),
    "yoy": lambda s: s["curve"].get("yoy"),
    "talk_growth": lambda s: (s["talk"] or {}).get("growth"),
    "intent": lambda s: s["voice"]["intent"],
    "stage": lambda s: s["stage"],
    "market": lambda s: s["market"],
}


def evaluate() -> int:
    sc, day, events = engine.scores(), db.today(), []
    prev = {r["trend_id"]: json.loads(r["payload"]) for r in db.rows(
        "SELECT s.trend_id, s.payload FROM score s JOIN (SELECT trend_id, MAX(day) d FROM score WHERE day<? GROUP BY trend_id) x ON x.trend_id=s.trend_id AND x.d=s.day", (day,))}  # fmt: skip
    for tid, s in sc.items():
        for key in ("stage", "market"):
            old = prev.get(tid, {}).get(key)
            if old and old != s[key] and "unknown" not in (old, s[key]):
                events.append((None, tid, key, {"from": old, "to": s[key]}, f"{key}:{tid}:{day}"))
    for r in db.rows("SELECT * FROM alert_rule"):
        for tid, s in sc.items():
            if (r["trend_id"] and r["trend_id"] != tid) or (r["sector"] and r["sector"] != s["sector"]):
                continue
            v = METRICS[r["metric"]](s)
            if v is None:
                continue
            hit = (
                v == r["threshold"]
                if r["op"] == "="
                else v >= float(r["threshold"])
                if r["op"] == ">="
                else v <= float(r["threshold"])
            )
            if hit:  # at most once a week per rule and trend
                events.append(
                    (
                        r["id"],
                        tid,
                        "rule",
                        {"metric": r["metric"], "op": r["op"], "threshold": r["threshold"], "value": v},
                        f"rule:{r['id']}:{tid}:{day // 7}",
                    )
                )
    with db.tx() as con:
        n = con.total_changes
        con.executemany("INSERT OR IGNORE INTO alert_event(rule_id,trend_id,kind,detail,created_at,dedupe) VALUES(?,?,?,?,?,?)",
                        [(a, b, c, json.dumps(d), db.now(), e) for a, b, c, d, e in events])  # fmt: skip
        return con.total_changes - n
