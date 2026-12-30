from app.agents.graph import apply_defaults, optimize, scoped_context, with_approved_answer
from app.domain.contracts import RepairPlan, Understanding, WorkOrder


def test_chat_without_work_orders_gets_a_conversation_worker():
    understood, _, orders = apply_defaults(Understanding(intent="chat"), {"request": "hi"})
    assert understood.intent == "chat"
    assert len(orders) == 1
    assert orders[0].worker == "conversation"
    assert orders[0].objective == "hi"


def test_conversation_worker_receives_recent_messages():
    history = [{"role": "user", "content": "Schedule a chest workout"}]
    result = scoped_context({"request": "What exercises?", "messages": history}, {"worker": "conversation"})
    assert result["messages"] == history


def test_invalid_optimizer_worker_returns_a_friendly_question(monkeypatch):
    monkeypatch.setattr("app.agents.graph.execution.event", lambda *_: None)
    monkeypatch.setattr(
        "app.agents.graph.openrouter.generate",
        lambda *args: RepairPlan(repairs=[WorkOrder(id="new", worker="conversation", objective="Answer")]),
    )
    result = optimize({"orders": [], "understanding": {"constraints": {}}, "turn": "turn"})
    assert result["route"] == "clarify"
    assert "worker" not in result["question"].lower()


def test_advice_is_kept_after_approval_but_not_rejection():
    result = {"response": "Saved."}
    candidate = {"answer": "Try push-ups."}
    assert with_approved_answer(result, candidate, True)["response"] == "Saved.\n\nTry push-ups."
    assert with_approved_answer(result, candidate, False) == result
