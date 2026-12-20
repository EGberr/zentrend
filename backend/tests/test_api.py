import json

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def api(market):
    with TestClient(app) as c:
        yield c


@pytest.mark.parametrize(
    "path",
    [
        "health",
        "overview",
        "trends/hojicha",
        "compare?ids=matcha,hojicha",
        "discoveries",
        "graph",
        "brands",
        "opportunities",
        "markets",
        "validation",
        "search?q=matcha",
        "alerts",
        "sources",
    ],
)
def test_every_read_answers(api, path):
    r = api.get(f"/api/{path}")
    assert r.status_code == 200, r.text
    json.dumps(r.json(), allow_nan=False)


def test_errors_are_clean(api):
    assert api.get("/api/trends/nope").status_code == 404
    assert api.get("/api/unknown").status_code == 404
    assert api.post("/api/ask", json={"question": "x"}).status_code == 422
    assert api.post("/api/sources/tiktok/run").status_code == 409
    assert api.post("/api/alerts", json={"metric": "velocity", "op": ">=", "threshold": "abc"}).status_code == 422


def test_ask_streams_an_answer(api):
    r = api.post("/api/ask", json={"question": "Quelles tendances food montent ?"})
    ev = [json.loads(x[6:]) for x in r.text.splitlines() if x.startswith("data: ")]
    assert ev[-1]["type"] == "done" and any(e["type"] == "evidence" for e in ev)


def test_brief_is_stored(api):
    api.post("/api/trends/hojicha/brief?lang=en")
    assert api.get("/api/trends/hojicha").json()["brief"]["lang"] == "en"


def test_alert_life_cycle(api):
    rid = api.post(
        "/api/alerts", json={"trend_id": "hojicha", "metric": "velocity", "op": ">=", "threshold": "50"}
    ).json()["id"]
    assert api.get("/api/overview").json()["unseen"] >= 1
    api.post("/api/alerts/seen")
    assert api.get("/api/overview").json()["unseen"] == 0
    assert api.delete(f"/api/alerts/{rid}").status_code == 200
    assert api.delete(f"/api/alerts/{rid}").status_code == 404


def test_imports(api):
    f = {"file": ("gt.csv", b"Week,matcha: (World)\n2026-12-06,90\n", "text/csv")}
    assert api.post("/api/import/series", files=f, data={"source": "google_trends"}).json()["added"] == 1
    assert (
        api.post("/api/import/document", files={"file": ("a.exe", b"MZ")}, data={"publisher": "x"}).status_code == 422
    )


def test_other_sites_cannot_drive_the_local_app(api):
    assert api.get("/api/health", headers={"host": "evil.example"}).status_code == 400
    assert api.post("/api/alerts/seen", headers={"origin": "https://evil.example"}).status_code == 403
    assert api.post("/api/alerts/seen", headers={"origin": "http://localhost:5177"}).status_code == 200


def test_static_files_cannot_escape_the_web_folder(api):
    for p in ("/..%2f..%2fbackend/app/config.py", "/%2e%2e/%2e%2e/backend/pyproject.toml", "//etc/passwd"):
        r = api.get(p)
        assert "ZENTREND" not in r.text and "root:" not in r.text
