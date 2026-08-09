from langchain_core.messages import HumanMessage, ToolMessage

from src.llm import ScriptedChatModel, get_chat_model


def test_scripted_model_goal_flow_and_factory(monkeypatch):
    monkeypatch.setenv("MODEL_ID", "fake")
    assert isinstance(get_chat_model(), ScriptedChatModel)

    # Three-step scripted goal flow: HITL confirm -> plan tool -> summary.
    model = ScriptedChatModel()
    msgs: list = [HumanMessage("I want to get to 22% body fat")]
    step1 = model.invoke(msgs)
    assert step1.tool_calls[0]["name"] == "confirm_goal_target"
    assert step1.tool_calls[0]["args"]["target_bf_pct"] == 22.0

    msgs += [step1, ToolMessage("confirmed", tool_call_id=step1.tool_calls[0]["id"])]
    step2 = model.invoke(msgs)
    assert step2.tool_calls[0]["name"] == "create_goal_plan"
    assert step2.tool_calls[0]["args"]["target_bf_pct"] == 22.0

    msgs += [step2, ToolMessage("{}", tool_call_id=step2.tool_calls[0]["id"])]
    step3 = model.invoke(msgs)
    assert not step3.tool_calls
    assert "plan" in step3.content.lower()
