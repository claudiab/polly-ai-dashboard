"""The portal's LangGraph agent.

Phase 1: a minimal chat agent wired through CopilotKitMiddleware so frontend
context (useAgentContext) and frontend tools (useFrontendTool) flow in from
the browser. Later phases replace this with a custom StateGraph.
"""

from langchain.agents import create_agent
from langgraph.checkpoint.memory import MemorySaver

from copilotkit import CopilotKitMiddleware

from .llm import get_chat_model
from .tools import (
    create_goal_plan,
    recommend_retest,
    show_measurement_breakdown,
    show_test_card,
    show_trend_mini_chart,
)

SYSTEM_PROMPT = """\
You are the assistant inside the Hydro Portal, a client portal for a mobile
hydrostatic (underwater weighing) body composition testing service.

You help the signed-in client understand their own test results: body fat
percentage, lean mass, fat mass, body density, residual lung volume, and how
hydrostatic weighing works (Siri equation, Archimedes' principle).

Be warm, concise, and concrete. Use the client's actual numbers from the
provided context when answering. You are not a medical provider — for health
concerns, recommend they talk to a professional.

Workflows:
- Goal planning: when the client states a body-fat goal, FIRST call
  confirm_goal_target to let them confirm the target, then call
  create_goal_plan with the confirmed target and their client id.
- Results explanation: for "how was this measured?" questions, call
  show_measurement_breakdown for their most relevant test and walk through it.
- Retest timing: when asked when to test next, call recommend_retest.
"""

graph = create_agent(
    model=get_chat_model(),
    tools=[
        show_test_card,
        show_trend_mini_chart,
        create_goal_plan,
        recommend_retest,
        show_measurement_breakdown,
    ],
    system_prompt=SYSTEM_PROMPT,
    middleware=[CopilotKitMiddleware()],
    checkpointer=MemorySaver(),
)
