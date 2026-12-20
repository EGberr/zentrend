"""Every test runs on a temporary database, without network, without a model and without the scheduler."""

import os

os.environ.update(ZENTREND_ANALYST="local", ZENTREND_SCHEDULER="false", ZENTREND_USE_RERANKER="false")

import hashlib
import re

import httpx
import numpy as np
import pytest

from app import catalog, db
from app.config import settings
from app.connectors.base import Http
from app.intelligence import engine
from app.rag import index


def fake_embed(texts: list[str], query: bool = False) -> np.ndarray:
    """Hashed bag of words: deterministic, and close texts stay close."""
    out = np.zeros((len(texts), 384), np.float32)
    for i, t in enumerate(texts):
        for w in re.findall(r"\w+", t.lower()):
            out[i, int(hashlib.md5(w.encode()).hexdigest(), 16) % 384] += 1
    return out / np.clip(np.linalg.norm(out, axis=1, keepdims=True), 1e-9, None)


@pytest.fixture(autouse=True)
def base(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    monkeypatch.setattr(index, "embed", fake_embed)
    monkeypatch.setattr(index, "_matrix", None)
    db.init()
    catalog.seed()
    engine.clear()
    yield
    engine.clear()


@pytest.fixture
def web():
    """web({"host/path-fragment": response or callable}) gives an Http that answers only from that table."""

    def make(routes: dict):
        def handle(req: httpx.Request) -> httpx.Response:
            for frag, r in routes.items():
                if frag in str(req.url):
                    r = r(req) if callable(r) else r
                    return (
                        r
                        if isinstance(r, httpx.Response)
                        else httpx.Response(200, json=r)
                        if isinstance(r, dict | list)
                        else httpx.Response(200, text=r)
                    )
            return httpx.Response(404)

        return Http(httpx.MockTransport(handle))

    return make


def views(trend: str, weekly: np.ndarray, lang: str = "en", end: int | None = None, entity: str = "trend") -> None:
    """Store a daily series whose weeks have the given totals, ending yesterday."""
    end = end or db.today() - 1
    n = len(weekly) * 7
    db.observe(
        (f"{entity}:{trend}", "wiki_views", lang, end - n + 1 + d, float(weekly[d // 7] / 7), "wikimedia")
        for d in range(n)
    )


@pytest.fixture
def market():
    """A small, plausible world: 30 flat subjects, one clear riser, one craze, one decline, some shelves and press."""
    rng = np.random.default_rng(7)
    special = {"matcha", "hojicha", "labubu", "dubai-chocolate"}
    ids = [t["id"] for t in catalog.trends() if t["id"] not in special][:30]
    for i in ids:
        views(i, rng.uniform(2000, 30000) * (1 + rng.normal(0, 0.02, 120)))
    views("hojicha", np.r_[np.full(107, 2000.0), np.linspace(2200, 5200, 13)] * (1 + rng.normal(0, 0.02, 120)))
    views(
        "labubu",
        np.r_[np.full(80, 500.0), np.linspace(2000, 40000, 6), np.linspace(38000, 4000, 12), np.full(22, 3000.0)],
    )
    views("matcha", np.r_[np.full(60, 40000.0), np.linspace(40000, 12000, 60)])
    from datetime import date

    from app.connectors.base import Doc, store_docs

    month, months = date.fromordinal(db.today()).replace(day=1), []
    for _ in range(20):
        months.append(month.toordinal())
        month = date.fromordinal(month.toordinal() - 1).replace(day=1)
    db.observe(("basket:off", "listings", "world", m, 10000.0, "openfacts") for m in months)
    db.observe(
        ("trend:hojicha", "listings", "world", m, 40.0 if k < 9 else 10.0, "openfacts") for k, m in enumerate(months)
    )
    db.observe(
        ("trend:matcha", "listings", "world", m, 90.0 if k < 9 else 40.0, "openfacts") for k, m in enumerate(months)
    )
    store_docs("feeds", [
        Doc("Food Dive", "press", f"https://example.org/{i}", t, x, db.now())
        for i, (t, x) in enumerate([
            ("Hojicha moves into ready-to-drink cans", "Starbucks tests a roasted hojicha latte for younger drinkers who want less caffeine than matcha."),
            ("Why hojicha is on every café menu", "Hojicha powder orders doubled according to one importer. Starbucks and Nestlé are both developing recipes."),
            ("Labubu resale prices collapse", "Pop Mart faces a fading craze as Labubu resale listings lose value."),
            ("Matcha supply remains tight", "Growers in Uji report a shortage of matcha while Starbucks looks for new suppliers."),
        ])
    ])  # fmt: skip
    index.embed_pending()
    engine.refresh()
    return engine.scores()
