"""Backend tools the agent can call; the frontend renders them as generative UI.

The tool NAME is the contract: useRenderTool registrations in the browser match
on it and render a component from the tool-call args.
"""

import json

from langchain_core.tools import tool

from . import db
from .goals import plan_goal, retest_recommendation
from .physics import bf_from_body_density, body_density_from_weighing


@tool
def show_test_card(test_id: int) -> str:
    """Display a visual card for one specific test inside the chat. Use when the
    client asks to see a particular test (their latest, their best, etc.).
    Pass the test id from the context data."""
    test = db.get_test(test_id)
    if test is None:
        return f"Test {test_id} not found."
    return json.dumps(test)


@tool
def show_trend_mini_chart(metric: str) -> str:
    """Display a small trend sparkline of one metric inside the chat.
    metric must be one of: body_fat_pct, lean_mass_kg, fat_mass_kg, body_weight_kg."""
    return f"Sparkline of {metric} displayed to the client."


@tool
def create_goal_plan(client_id: int, target_bf_pct: float) -> str:
    """Build a milestone plan toward a target body-fat %, paced by the client's
    own progress rate, and display it as a card in the chat. Call this only
    AFTER the client has confirmed the target via confirm_goal_target.
    Pass the client id from the context data."""
    tests = db.get_tests(client_id)
    if not tests:
        return "No test history found for that client."
    return json.dumps(plan_goal(tests, target_bf_pct))


@tool
def recommend_retest(client_id: int) -> str:
    """Recommend when the client should schedule their next hydrostatic test,
    based on their testing cadence and current rate of change, and display it
    as a card in the chat. Pass the client id from the context data."""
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
    body_volume = (t["body_weight_kg"] - t["underwater_weight_kg"]) / t["water_density"] - t[
        "residual_volume_l"
    ]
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
