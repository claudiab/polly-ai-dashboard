"""Progress Report CoAgent: a custom LangGraph StateGraph whose state streams
to the browser via AG-UI STATE_SNAPSHOT/STATE_DELTA events at each node
boundary — the ReportPanel fills in as the pipeline advances.

    START -> fetch_history -> compute_trends -> compare_norms
          -> write_section (loops once per section, one LLM call each)
          -> finalize -> END

Only write_section touches the LLM; everything before it is pure Python.
"""

import re
from datetime import date
from typing import Optional

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from copilotkit import CopilotKitState

from . import db, report_cache, usage
from .llm import get_chat_model
from .report import compare_norms, compute_trends

SECTIONS = ["Summary", "Body Fat Trend", "Lean Mass", "Norms Comparison", "Recommendations"]

WRITER_SYSTEM = (
    "You write one section of a client-facing body composition progress report "
    "for a hydrostatic testing service. Warm, encouraging, concrete, 2-4 sentences. "
    "Use the client's actual numbers. No medical advice. Write body prose only — "
    "no headings, no markdown, and do not repeat the section title."
)


class ReportState(CopilotKitState):
    client_id: Optional[int]
    force: Optional[bool]  # bypass the report cache (the Regenerate button)
    phase: str
    client: dict
    tests: list
    trends: dict
    norms_comparison: dict
    report: dict


def fetch_history(state: ReportState) -> dict:
    client_id = state.get("client_id")
    client = db.get_client(client_id) if client_id else None
    if client is None:
        return {"phase": "error", "report": {"sections": []}}
    # This state streams to the browser via AG-UI snapshots — drop PII the
    # report doesn't need.
    client = {k: v for k, v in client.items() if k != "email"}
    tests = db.get_tests(client_id)
    # No history -> nothing to report on; without this the pipeline would
    # write confident prose about a fabricated 0.0% body fat.
    if not tests:
        return {"phase": "error", "report": {"sections": []}}
    # Cache hit: the report for this exact test history already exists — skip
    # the whole pipeline (and its 5 LLM calls) and jump straight to END.
    if tests and not state.get("force"):
        cached = report_cache.get_report(client_id, tests[-1]["id"])
        if cached:
            return {"client": client, "tests": tests, "report": cached, "phase": "done"}
    return {
        "client": client,
        "tests": tests,
        "report": {"sections": []},
        "phase": "computing",
    }


def compute_trends_node(state: ReportState) -> dict:
    return {"trends": compute_trends(state["tests"]), "phase": "comparing"}


def compare_norms_node(state: ReportState) -> dict:
    client, tests = state["client"], state["tests"]
    band = db.get_norm_band(client["sex"], client["age"])
    latest_bf = tests[-1]["body_fat_pct"] if tests else 0.0
    return {"norms_comparison": compare_norms(latest_bf, band), "phase": "writing"}


def write_section(state: ReportState) -> dict:
    sections = state["report"]["sections"]
    title = SECTIONS[len(sections)]
    client = state["client"]
    prompt = (
        f"Write the report section '{title}'.\n"
        f"Client: {client['first_name']}, {client['sex']}, age {client['age']}.\n"
        f"Trends: {state['trends']}\n"
        f"Norms comparison: {state['norms_comparison']}\n"
        f"Sections already written: {[s['title'] for s in sections]}"
    )
    # Attribute this section's tokens to the client even when the graph is
    # invoked directly (tests) rather than through the metering middleware.
    token = usage.current_client_id.set(client["id"])
    try:
        reply = get_chat_model(feature="report").invoke(
            [SystemMessage(WRITER_SYSTEM), HumanMessage(prompt)]
        )
    finally:
        usage.current_client_id.reset(token)
    content = re.sub(r"^\s*#{1,6}\s*.*\n+", "", reply.text)  # drop any leaked md heading
    new_sections = sections + [{"title": title, "content": content.strip()}]
    return {"report": {"sections": new_sections}}


def sections_remaining(state: ReportState) -> str:
    if state["phase"] == "error":
        return "finalize"
    return "write_section" if len(state["report"]["sections"]) < len(SECTIONS) else "finalize"


def finalize(state: ReportState) -> dict:
    if state.get("phase") == "error":
        return {"phase": "error"}
    report = {**state["report"], "generated_on": date.today().isoformat()}
    tests = state.get("tests") or []
    if tests:
        report_cache.put_report(state["client"]["id"], tests[-1]["id"], report)
    return {"phase": "done", "report": report}


builder = StateGraph(ReportState)
builder.add_node("fetch_history", fetch_history)
builder.add_node("compute_trends", compute_trends_node)
builder.add_node("compare_norms", compare_norms_node)
builder.add_node("write_section", write_section)
builder.add_node("finalize", finalize)

builder.add_edge(START, "fetch_history")
builder.add_conditional_edges(
    "fetch_history",
    # error -> finalize; cache hit arrives already "done" -> straight to END.
    lambda s: "finalize"
    if s["phase"] == "error"
    else END
    if s["phase"] == "done"
    else "compute_trends",
    ["finalize", "compute_trends", END],
)
builder.add_edge("compute_trends", "compare_norms")
builder.add_conditional_edges("compare_norms", sections_remaining, ["write_section", "finalize"])
builder.add_conditional_edges("write_section", sections_remaining, ["write_section", "finalize"])
builder.add_edge("finalize", END)

report_graph = builder.compile(checkpointer=MemorySaver())
