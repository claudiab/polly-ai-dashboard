"""REST endpoints + daily-cap middleware, via FastAPI's TestClient.

MODEL_ID is forced to "fake" before importing main so the agent graph builds
the keyless scripted model (never a real LLM client) at import time.
"""

import os

os.environ["MODEL_ID"] = "fake"

import pytest
from fastapi.testclient import TestClient

import main
from src import db, usage
from src.limits import DEFAULT_CAP


@pytest.fixture()
def client():
    return TestClient(main.app)


def test_health_and_client_endpoints(client):
    assert client.get("/health").json() == {"status": "ok"}
    clients = client.get("/api/clients").json()
    assert clients, "seeded db expected (run: uv run python -m src.seed)"
    one = client.get(f"/api/clients/{clients[0]['id']}").json()
    assert one["id"] == clients[0]["id"]
    assert isinstance(one["age"], int)
    tests = client.get(f"/api/clients/{clients[0]['id']}/tests").json()
    assert tests and tests[0]["client_id"] == clients[0]["id"]


def test_unknown_ids_return_404(client):
    assert client.get("/api/clients/999999").status_code == 404
    assert client.get("/api/clients/999999/tests").status_code == 404
    assert client.get("/api/norms", params={"sex": "M", "age": 999}).status_code == 404


def test_norms_lowercase_sex_normalized(client):
    band = client.get("/api/norms", params={"sex": "f", "age": 25}).json()
    assert band["sex"] == "F"
    assert band["age_min"] <= 25 <= band["age_max"]


def test_agent_post_refused_once_over_daily_cap(client, tmp_path, monkeypatch):
    # Middleware must 429 before the agent (or any model) is touched.
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "cap-test.db")
    monkeypatch.delenv("DAILY_TOKEN_CAP", raising=False)
    usage.log_usage("chat", "fake", DEFAULT_CAP, 1, client_id=42)
    res = client.post("/agent", json={"state": {"client_id": 42}})
    assert res.status_code == 429
    assert "budget" in res.json()["detail"].lower()
