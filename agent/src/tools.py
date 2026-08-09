"""Backend tools the agent can call; the frontend renders them as generative UI.

The tool NAME is the contract: useRenderTool registrations in the browser match
on it and render a component from the tool-call args.
"""

import json

from langchain_core.tools import tool

from . import db, usage
from .goals import plan_goal, retest_recommendation
from .physics import bf_from_body_density, body_density_from_weighing
from .report import METRICS

# Body-fat targets outside this band are physiologically implausible; reject
# them at the tool boundary so a hallucinated number can't reach the planner.
MIN_TARGET_BF, MAX_TARGET_BF = 2.0, 60.0


def _not_yours(requested_client_id: int | None) -> bool:
    """True when the request is attributed to a client (via the cap middleware's
    contextvar) and the model asked about a DIFFERENT client — blocks the LLM
    cross-wiring clients by hallucinated id. Unattributed calls (tests, direct
    graph runs) are not scoped."""
    ctx = usage.current_client_id.get()
    return ctx is not None and requested_client_id != ctx


@tool
def show_test_card(test_id: int) -> str:
    """Display a visual card for one specific test inside the chat. Use when the
    client asks to see a particular test (their latest, their best, etc.).
    Pass the test id from the context data."""
    test = db.get_test(test_id)
    if test is None:
        return f"Test {test_id} not found."
    if _not_yours(test["client_id"]):
        return "That test isn't in this client's history."
    return json.dumps(test)


@tool
def show_trend_mini_chart(metric: str) -> str:
    """Display a small trend sparkline of one metric inside the chat.
    metric must be one of: body_fat_pct, lean_mass_kg, fat_mass_kg, body_weight_kg."""
    if metric not in METRICS:
        return f"Unknown metric '{metric}' — choose one of: {', '.join(METRICS)}."
    return f"Sparkline of {metric} displayed to the client."


@tool
def create_goal_plan(client_id: int, target_bf_pct: float) -> str:
    """Build a milestone plan toward a target body-fat %, paced by the client's
    own progress rate, and display it as a card in the chat. Call this only
    AFTER the client has confirmed the target via confirm_goal_target.
    Pass the client id from the context data."""
    if _not_yours(client_id):
        return "That's a different client — plans can only be built for the signed-in client."
    if not (MIN_TARGET_BF <= target_bf_pct <= MAX_TARGET_BF):
        return (
            f"A target of {target_bf_pct}% body fat isn't a realistic goal — "
            f"please pick a value between {MIN_TARGET_BF}% and {MAX_TARGET_BF}%."
        )
    tests = db.get_tests(client_id)
    if not tests:
        return "No test history found for that client."
    return json.dumps(plan_goal(tests, target_bf_pct))


@tool
def recommend_retest(client_id: int) -> str:
    """Recommend when the client should schedule their next hydrostatic test,
    based on their testing cadence and current rate of change, and display it
    as a card in the chat. Pass the client id from the context data."""
    if _not_yours(client_id):
        return "That's a different client — recommendations apply to the signed-in client only."
    tests = db.get_tests(client_id)
    if not tests:
        return "No test history found for that client."
    return json.dumps(retest_recommendation(tests))


@tool
def show_measurement_breakdown(test_id: int) -> str:
    """Explain how one hydrostatic test computed the client's body fat %, as a
    step-by-step equation card in the chat (Archimedes -> body density -> Siri).
    Use when the client asks how their result was measured or calculated."""
    t = db.get_test(test_id)
    if t is None:
        return f"Test {test_id} not found."
    if _not_yours(t["client_id"]):
        return "That test isn't in this client's history."
    body_volume = (t["body_weight_kg"] - t["underwater_weight_kg"]) / t["water_density"] - t[
        "residual_volume_l"
    ]
    if body_volume <= 0:
        return f"Test {test_id} has implausible weighing values — cannot compute a breakdown."
    db_ = body_density_from_weighing(
        t["body_weight_kg"], t["underwater_weight_kg"], t["residual_volume_l"], t["water_density"]
    )
    return json.dumps(
        {
            "test_date": t["test_date"],
            "dry_weight_kg": t["body_weight_kg"],
            "underwater_weight_kg": t["underwater_weight_kg"],
            "water_temp_c": t["water_temp_c"],
            "water_density": t["water_density"],
            "residual_volume_l": t["residual_volume_l"],
            "body_volume_l": round(body_volume, 2),
            "body_density": round(db_, 5),
            "body_fat_pct": round(bf_from_body_density(db_), 1),
        }
    )
