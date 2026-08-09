import src.report_agent as report_agent_module
from src.report_agent import report_graph


def test_report_graph_unknown_client_errors_without_llm(monkeypatch):
    # Missing client short-circuits fetch_history -> finalize; write_section
    # (the only LLM node) must never run.
    def _no_llm(**kwargs):
        raise AssertionError("LLM must not be called on the error path")

    monkeypatch.setattr(report_agent_module, "get_chat_model", _no_llm)
    result = report_graph.invoke(
        {
            "client_id": 999999,
            "force": False,
            "phase": "fetching",
            "trends": {},
            "norms_comparison": {},
            "report": {"sections": []},
            "messages": [],
        },
        {"configurable": {"thread_id": "err-1"}},
    )
    assert result["phase"] == "error"
    assert result["report"]["sections"] == []
