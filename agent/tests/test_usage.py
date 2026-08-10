import pytest
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, LLMResult

from src import db, usage


@pytest.fixture()
def tmp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "usage-test.db")


def test_log_and_daily_sum(tmp_db):
    usage.log_usage("chat", "fake", 100, 20, client_id=1)
    usage.log_usage("report", "fake", 50, 10, client_id=1)
    usage.log_usage("chat", "fake", 5, 5, client_id=2)
    assert usage.tokens_today(1) == 180
    assert usage.tokens_today(2) == 10
    assert usage.tokens_today(99) == 0


def test_summary_shape(tmp_db):
    usage.log_usage("chat", "fake", 100, 20, client_id=1)
    usage.log_usage("report", "fake", 50, 10, client_id=2)
    s = usage.summary()
    assert s["totals"] == {"calls": 2, "input_tokens": 150, "output_tokens": 30}
    assert {f["feature"] for f in s["by_feature"]} == {"chat", "report"}
    assert {c["client_id"] for c in s["by_client"]} == {1, 2}
    # A day with no usage sums to zero, not an error.
    assert usage.summary("1999-01-01")["totals"]["calls"] == 0


def test_null_bucket_counts_unattributed_spend(tmp_db):
    usage.log_usage("chat", "fake", 7, 3)  # no client id, no contextvar
    assert usage.tokens_today(None) == 10
    assert usage.tokens_today(1) == 0


def test_contextvar_attribution(tmp_db):
    token = usage.current_client_id.set(7)
    try:
        usage.log_usage("chat", "fake", 1, 1)
    finally:
        usage.current_client_id.reset(token)
    assert usage.tokens_today(7) == 2


def test_callback_reads_usage_metadata(tmp_db):
    msg = AIMessage(
        content="hi",
        usage_metadata={"input_tokens": 11, "output_tokens": 3, "total_tokens": 14},
    )
    result = LLMResult(generations=[[ChatGeneration(message=msg)]])
    usage.UsageCallback("chat", "test-model").on_llm_end(result)
    s = usage.summary()
    assert s["totals"] == {"calls": 1, "input_tokens": 11, "output_tokens": 3}


def test_callback_tolerates_missing_metadata(tmp_db):
    # The fake model emits no usage_metadata; the call is still counted.
    result = LLMResult(generations=[[ChatGeneration(message=AIMessage(content="x"))]])
    usage.UsageCallback("chat", "fake").on_llm_end(result)
    assert usage.summary()["totals"] == {"calls": 1, "input_tokens": 0, "output_tokens": 0}
