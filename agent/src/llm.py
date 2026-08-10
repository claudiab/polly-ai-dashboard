"""Chat-model factory. MODEL_ID env var picks the model; Gemini is the default.

Swap to Claude by setting MODEL_ID=claude-sonnet-5 (and installing
langchain-anthropic + setting ANTHROPIC_API_KEY).
"""

import os

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult

from .usage import UsageCallback

DEFAULT_MODEL = "gemini-2.5-flash"


class ScriptedChatModel(BaseChatModel):
    """Keyless stand-in for offline pipeline testing (MODEL_ID=fake).

    Replies are scripted off the last user message so the full wire path can
    be exercised — including a real frontend tool call when the message
    mentions "lean mass".
    """

    @property
    def _llm_type(self) -> str:
        return "scripted-fake"

    def bind_tools(self, tools, **kwargs):  # tools arrive via CopilotKitMiddleware
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        import re

        last_human_idx = max(
            (i for i, m in enumerate(messages) if m.type == "human"), default=-1
        )
        text = str(messages[last_human_idx].content).lower() if last_human_idx >= 0 else ""
        after = messages[last_human_idx + 1 :]
        answered_tool = any(m.type == "tool" for m in after)
        # Tool names this scripted model already called since the user's last message.
        called = [
            tc["name"] for m in after if getattr(m, "tool_calls", None) for tc in m.tool_calls
        ]

        def call(name: str, args: dict) -> AIMessage:
            return AIMessage(
                content="", tool_calls=[{"name": name, "args": args, "id": f"call_{len(called) + 1}"}]
            )

        percent = re.search(r"(\d+(?:\.\d+)?)\s*%", text)
        # NOTE: the scripted model can't read frontend context, so ids are
        # hardcoded for the demo client (Maya Torres: client 1, tests 1-7).
        # A real model picks these from the useAgentContext data.
        demo_client, demo_test = 1, 7

        if text.startswith("write the report section"):
            title = text.split("'")[1] if "'" in text else "section"
            msg = AIMessage(
                content=f"(fake model) This is the {title} section: your numbers are moving "
                "in a healthy direction, and the underlying trend math above is real even "
                "though this prose is canned. Add a GOOGLE_API_KEY for a real narrative."
            )
        elif ("goal" in text or "get to" in text) and percent:
            # Three-step flow: HITL confirm -> backend plan tool -> summary.
            # A "Not now" click answers the confirm tool with "cancelled" —
            # honor it instead of planning anyway.
            cancelled = any(
                m.type == "tool" and "cancel" in str(m.content).lower() for m in after
            )
            target = float(percent.group(1))
            if cancelled:
                msg = AIMessage(
                    content="(fake model) No problem — we'll skip the plan. "
                    "Tell me a new target whenever you're ready."
                )
            elif "confirm_goal_target" not in called:
                msg = call("confirm_goal_target", {"target_bf_pct": target})
            elif "create_goal_plan" not in called:
                msg = call("create_goal_plan", {"client_id": demo_client, "target_bf_pct": target})
            else:
                msg = AIMessage(
                    content="(fake model) Your milestone plan is in the card above — "
                    "the pacing math comes from your real test history."
                )
        elif "retest" in text or "next test" in text:
            if "recommend_retest" not in called:
                msg = call("recommend_retest", {"client_id": demo_client})
            else:
                msg = AIMessage(
                    content="(fake model) My retest recommendation is in the card above."
                )
        elif "measured" in text or "breakdown" in text or "explain" in text:
            if "show_measurement_breakdown" not in called:
                msg = call("show_measurement_breakdown", {"test_id": demo_test})
            else:
                msg = AIMessage(
                    content="(fake model) That's the full chain: underwater weighing gives "
                    "body density via Archimedes, and the Siri equation converts it to body fat %."
                )
        elif "card" in text and not answered_tool:
            msg = call("show_test_card", {"test_id": demo_test})
        elif ("sparkline" in text or "trend" in text) and not answered_tool:
            msg = call("show_trend_mini_chart", {"metric": "body_fat_pct"})
        elif "lean mass" in text and not answered_tool:
            msg = call("set_chart_metric", {"metric": "lean_mass_kg"})
        elif answered_tool:
            msg = AIMessage(content="(fake model) Done — rendered above.")
        else:
            msg = AIMessage(
                content="(fake model) Hello! The portal wiring works end-to-end. "
                "Set MODEL_ID=gemini-2.5-flash and a GOOGLE_API_KEY in .env for real answers."
            )
        return ChatResult(generations=[ChatGeneration(message=msg)])


def get_chat_model(feature: str = "chat") -> BaseChatModel:
    """`feature` tags this model's usage_log rows (chat vs report)."""
    model_id = os.environ.get("MODEL_ID", DEFAULT_MODEL)
    callbacks = [UsageCallback(feature, model_id)]
    if model_id == "fake":
        return ScriptedChatModel(callbacks=callbacks)
    if model_id.startswith("claude"):
        from langchain_anthropic import ChatAnthropic

        # No temperature/top_p/top_k: Claude 5 models reject non-default sampling params.
        return ChatAnthropic(model=model_id, max_tokens=4096, callbacks=callbacks)
    from langchain_google_genai import ChatGoogleGenerativeAI

    return ChatGoogleGenerativeAI(model=model_id, callbacks=callbacks)
