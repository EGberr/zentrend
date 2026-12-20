"""Pure time-series functions (NumPy only): weekly aggregation, growth, seasonality, forecasting."""

from __future__ import annotations

import numpy as np

EPS = 1e-9


def weekly(days: np.ndarray, values: np.ndarray, end: int) -> np.ndarray:
    """Seven-day totals ending on `end`, oldest first. Each week is 7 x its median day, so a single-day spike
    (bots, a news link) does not read as a trend. Weeks with fewer than 4 observed days are NaN."""
    if len(days) == 0:
        return np.zeros(0)
    ok = days <= end
    days, values = days[ok], values[ok]
    if len(days) == 0:
        return np.zeros(0)
    n = (end - int(days.min())) // 7 + 1
    grid = np.full((n, 7), np.nan)
    back = end - days
    grid[n - 1 - back // 7, 6 - back % 7] = values
    count = np.sum(~np.isnan(grid), axis=1)
    out = np.full(n, np.nan)
    good = count >= 4
    out[good] = np.nanmedian(grid[good], axis=1) * 7
    return out


def fill(w: np.ndarray) -> np.ndarray:
    """Drop the leading gap and interpolate the inner ones."""
    idx = np.flatnonzero(~np.isnan(w))
    if len(idx) == 0:
        return np.zeros(0)
    w = w[idx[0] :]
    idx = idx - idx[0]
    return np.interp(np.arange(len(w)), idx, w[idx])


def smooth(w: np.ndarray, k: int = 4) -> np.ndarray:
    """Trailing mean."""
    if len(w) == 0:
        return w
    c = np.cumsum(np.insert(w, 0, 0.0))
    return np.array([(c[i + 1] - c[max(0, i + 1 - k)]) / min(i + 1, k) for i in range(len(w))])


def change(w: np.ndarray, recent: int, prior: int, gap: int = 0) -> float | None:
    """Log change of the mean of the last `recent` weeks against `prior` weeks ending `gap` weeks earlier."""
    if len(w) < recent + gap + prior:
        return None
    a, b = w[-recent:].mean(), w[len(w) - recent - gap - prior : len(w) - recent - gap].mean()
    return float(np.log((a + 1) / (b + 1)))


def pct(log_change: float | None) -> float | None:
    return None if log_change is None else float(np.expm1(log_change) * 100)


def noise(w: np.ndarray) -> float:
    """Typical week-to-week move on the log scale (robust)."""
    if len(w) < 8:
        return 1.0
    d = np.diff(np.log(w[-53:] + 1))
    return float(max(1.4826 * np.median(np.abs(d - np.median(d))), 0.02))


def seasonal_factor(w: np.ndarray, recent: int, gap_prior: int) -> float | None:
    """The same comparison one year earlier: what the calendar alone usually does."""
    return change(w[:-52], recent, gap_prior) if len(w) >= 52 + recent + gap_prior else None


# ── forecast ─────────────────────────────────────────────────────────────────
H = 13


def _flat(y: np.ndarray, h: int) -> np.ndarray:
    return np.full(h, y[-4:].mean())


def _damped(y: np.ndarray, h: int, phi: float = 0.85) -> np.ndarray:
    n = min(13, len(y))
    slope = np.polyfit(np.arange(n), y[-n:], 1)[0]
    return y[-4:].mean() + slope * np.cumsum(phi ** np.arange(1, h + 1))


def _seasonal(y: np.ndarray, h: int) -> np.ndarray:
    """Last year's shape, shifted to today's level (shape damped by half)."""
    ref = y[-52 - 4 : -52].mean()
    return y[-4:].mean() + 0.5 * (y[-52 : -52 + h] - ref)


MODELS = {"flat": (_flat, 8), "damped": (_damped, 17), "seasonal": (_seasonal, 60)}


TOO_WRONG = 60  # usual error, in %, above which a projection is not worth showing


def forecast(w: np.ndarray, h: int = H, folds: int = 8) -> dict | None:
    """Pick the model with the lowest rolling-origin error on this very series, and report that error.

    Intervals are the empirical 10th-90th percentiles of past errors, not a theoretical formula. `skill` is the
    error reduction against 'nothing changes'; a skill of 0 means the simple guess was kept. A series too erratic to be projected gets no forecast."""
    if len(w) < 8 + h + folds:
        return None
    y = np.log(w + 1)
    errors: dict[str, np.ndarray] = {}
    origins = [len(y) - h - 3 * i for i in range(folds) if len(y) - h - 3 * i >= 17]
    if len(origins) < 4:
        return None
    for name, (f, need) in MODELS.items():
        usable = [o for o in origins if o >= need]
        if len(usable) == len(origins):
            errors[name] = np.array([y[o : o + h] - f(y[:o], h) for o in usable])
    mae = {k: float(np.abs(e).mean()) for k, e in errors.items()}
    best = min(mae, key=mae.get)  # type: ignore[arg-type]
    if mae[best] > 0.97 * mae["flat"]:
        best = "flat"
    if np.expm1(mae[best]) * 100 > TOO_WRONG:
        return None
    mid = MODELS[best][0](y, h)
    lo, hi = np.quantile(errors[best], [0.1, 0.9], axis=0)
    lo, hi = np.minimum.accumulate(np.minimum(lo, 0)), np.maximum.accumulate(np.maximum(hi, 0))
    back = lambda v: np.maximum(np.exp(v) - 1, 0)  # noqa: E731
    return {
        "model": best,
        "weeks": h,
        "mid": back(mid).round(1).tolist(),
        "low": back(mid + lo).round(1).tolist(),
        "high": back(mid + hi).round(1).tolist(),
        "error_pct": round(float(np.expm1(mae[best]) * 100), 1),
        "skill": round(1 - mae[best] / max(mae["flat"], EPS), 3),
        "change_pct": round(float(np.expm1(mid[-1] - y[-4:].mean()) * 100), 1),
    }
