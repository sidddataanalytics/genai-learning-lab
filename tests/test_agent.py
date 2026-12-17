"""Checks for rag_lab.agent.run_agent.

No real model is used. ScriptedLLM plays the model's part by giving a
prepared list of replies, one per call, so each test knows exactly what
the "model" will do. The tools are fakes too, so these tests check only
the loop, not the calculator.

They fail with NotImplementedError until you write run_agent.
"""

import copy

from rag_lab.agent import run_agent


class ScriptedLLM:
    """A fake model that replies from a script and records what it saw."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.seen = []        # a snapshot of the history at each call
        self.history = None   # the live history list (grows as the agent runs)

    def __call__(self, history):
        self.seen.append(copy.deepcopy(history))
        self.history = history
        if not self.replies:
            raise AssertionError("llm was called more times than scripted")
        return self.replies.pop(0)


def fake_tools(calls):
    """Fake tools that note each input in `calls`; the calculator always says "5"."""

    def fake_calculator(text):
        calls.append(("calculator", text))
        return "5"

    def fake_search(text):
        calls.append(("search", text))
        return "[1] a passage"

    return {"calculator": fake_calculator, "search_documents": fake_search}


# Proves a "final" reply on the first step is returned as the answer,
# and that the history starts with a system message naming every tool,
# then the user's question.
def test_answers_directly():
    llm = ScriptedLLM([{"action": "final", "answer": "Paris"}])

    answer = run_agent("Capital of France?", llm, fake_tools([]))

    assert answer == "Paris"
    assert len(llm.seen) == 1
    first_call = llm.seen[0]
    assert len(first_call) == 2
    assert first_call[0]["role"] == "system"
    assert "calculator" in first_call[0]["content"]
    assert "search_documents" in first_call[0]["content"]
    assert first_call[1] == {"role": "user", "content": "Capital of France?"}


# Proves the tool the model asks for is run once with its input, and that
# both the request and the result are in the history the model sees next.
def test_uses_calculator_once_then_answers():
    tool_reply = {"action": "tool", "name": "calculator", "input": "2 + 3"}
    llm = ScriptedLLM([tool_reply, {"action": "final", "answer": "It is 5"}])
    calls = []

    answer = run_agent("What is 2 + 3?", llm, fake_tools(calls))

    assert answer == "It is 5"
    assert calls == [("calculator", "2 + 3")]
    second_call = llm.seen[1]
    assert second_call[-2] == {"role": "assistant", "content": tool_reply}
    assert second_call[-1] == {"role": "tool", "name": "calculator", "content": "5"}


# Proves an unknown tool name is reported back to the model as an error
# message instead of crashing, and the model then gets another turn.
def test_unknown_tool_is_reported_to_model():
    llm = ScriptedLLM([
        {"action": "tool", "name": "weather", "input": "Mumbai"},
        {"action": "final", "answer": "Sorry, I can't check the weather."},
    ])

    answer = run_agent("Weather in Mumbai?", llm, fake_tools([]))

    assert answer == "Sorry, I can't check the weather."
    last = llm.seen[1][-1]
    assert last["role"] == "tool"
    assert last["content"].startswith("Error: unknown tool")
    assert "weather" in last["content"]


# Proves a tool that raises an exception is reported back as "Error: ..."
# with the exception's message, instead of crashing the agent.
def test_tool_error_is_reported_to_model():
    def broken_calculator(text):
        raise ValueError("expression is incomplete")

    llm = ScriptedLLM([
        {"action": "tool", "name": "calculator", "input": "2 +"},
        {"action": "final", "answer": "I couldn't work that out."},
    ])

    answer = run_agent("What is 2 + ?", llm, {"calculator": broken_calculator})

    assert answer == "I couldn't work that out."
    last = llm.seen[1][-1]
    assert last["content"].startswith("Error:")
    assert "expression is incomplete" in last["content"]


# Proves the loop stops after max_steps calls with a clear message, and
# that every tool result was appended to the same history list.
def test_stops_after_max_steps():
    keep_searching = {"action": "tool", "name": "search_documents", "input": "BCBS 239"}
    llm = ScriptedLLM([keep_searching] * 10)
    calls = []

    answer = run_agent("Summarise BCBS 239", llm, fake_tools(calls), max_steps=3)

    assert answer.startswith("Stopped:")
    assert len(llm.seen) == 3
    assert len(calls) == 3
    tool_messages = [m for m in llm.history if m["role"] == "tool"]
    assert len(tool_messages) == 3


# Proves the default step limit is 5.
def test_default_max_steps_is_five():
    keep_calculating = {"action": "tool", "name": "calculator", "input": "1 + 1"}
    llm = ScriptedLLM([keep_calculating] * 10)

    answer = run_agent("Loop forever", llm, fake_tools([]))

    assert answer.startswith("Stopped:")
    assert len(llm.seen) == 5


# Proves the stored request matches a fresh copy of the model's reply, so
# a reply changed in place (e.g. a field removed) is noticed.
def test_assistant_message_matches_reply_exactly():
    llm = ScriptedLLM([
        {"action": "tool", "name": "calculator", "input": "2 + 3"},
        {"action": "final", "answer": "It is 5"},
    ])

    run_agent("What is 2 + 3?", llm, fake_tools([]))

    expected = {"action": "tool", "name": "calculator", "input": "2 + 3"}
    assert llm.seen[1][-2] == {"role": "assistant", "content": expected}


# Proves the step-limit message says how many steps were allowed.
def test_stop_message_mentions_step_limit():
    keep_searching = {"action": "tool", "name": "search_documents", "input": "BCBS 239"}
    llm = ScriptedLLM([keep_searching] * 10)

    answer = run_agent("Summarise BCBS 239", llm, fake_tools([]), max_steps=3)

    assert answer.startswith("Stopped:")
    assert "3" in answer
