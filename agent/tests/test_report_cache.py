import sqlite3

import pytest

import src.report_agent as report_agent_module
from src import db, report_cache
from src.report_agent import report_graph


@pytest.fixture()
def tmp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "cache-test.db")


def test_put_get_roundtrip_and_replace(tmp_db):
    assert report_cache.get_report(1, 7) is None
    report = {"sections": [{"title": "Summary", "content": "hi"}], "generated_on": "2026-08-08"}
    report_cache.put_report(1, 7, report)
    assert report_cache.get_report(1, 7) == report
    report_cache.put_report(1, 7, {**report, "generated_on": "2026-08-09"})
    assert report_cache.get_report(1, 7)["generated_on"] == "2026-08-09"
    assert report_cache.get_report(1, 8) is None  # new test id = new key


def _run(client_id: int, thread: str, force: bool = False) -> dict:
    return report_graph.invoke(
        {
            "client_id": client_id,
            "force": force,
            "phase": "fetching",
            "trends": {},
            "norms_comparison": {},
            "report": {"sections": []},
            "messages": [],
        },
        {"configurable": {"thread_id": thread}},
    )


def test_graph_caches_and_skips_llm_on_second_run(monkeypatch):
    # Runs against the real seeded hydro.db with the scripted model.
    monkeypatch.setenv("MODEL_ID", "fake")
    client_id = 2
    tests = db.get_tests(client_id)
    assert tests, "seeded db expected (run: uv run python -m src.seed)"
    latest = tests[-1]["id"]
    with sqlite3.connect(db.DB_PATH) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS report_cache (client_id, latest_test_id, report_json, created_at, PRIMARY KEY (client_id, latest_test_id))")
        conn.execute("DELETE FROM report_cache WHERE client_id = ?", (client_id,))

    first = _run(client_id, "cache-t1")
    assert first["phase"] == "done"
    assert len(first["report"]["sections"]) == 5
    assert report_cache.get_report(client_id, latest) is not None

    # Second run must be served from cache: if the LLM is touched, this raises.
    def _no_llm(**kwargs):
        raise AssertionError("LLM was called on a cache hit")

    monkeypatch.setattr(report_agent_module, "get_chat_model", _no_llm)
    second = _run(client_id, "cache-t2")
    assert second["phase"] == "done"
    assert second["report"]["sections"] == first["report"]["sections"]

    # force=True bypasses the cache — with the LLM stubbed out it must fail.
    with pytest.raises(AssertionError, match="cache hit"):
        _run(client_id, "cache-t3", force=True)
