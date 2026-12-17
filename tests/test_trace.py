"""Checks for rag_lab.trace. No network, no model, no timing.

Every number of seconds below is made up, so each test knows the exact
result. Nothing is actually timed.

They fail with NotImplementedError until you write the four functions.
"""

import pytest

from rag_lab.trace import add_step, format_trace, start_trace, summarise_trace

QUESTION = "How quickly must risk data be available in a crisis?"


def example_trace():
    """A made-up four-step run. The two model steps tie as the slowest."""
    return {
        "name": QUESTION,
        "steps": [
            {"kind": "retrieve", "detail": "search bcbs239, k=3", "seconds": 0.12},
            {"kind": "model", "detail": "answer prompt", "seconds": 1.75},
            {"kind": "tool", "detail": "calculator 5 / 14", "seconds": 0.01},
            {"kind": "model", "detail": "final answer", "seconds": 1.75},
        ],
    }


# ---------- start_trace ----------

# Proves a new trace has the name and an empty list of steps.
def test_start_trace():
    assert start_trace(QUESTION) == {"name": QUESTION, "steps": []}


# Proves an empty or spaces-only name is refused.
@pytest.mark.parametrize("bad_name", ["", "   "])
def test_start_trace_rejects_empty_name(bad_name):
    with pytest.raises(ValueError):
        start_trace(bad_name)


# ---------- add_step ----------

# Proves a step is appended with exactly three keys, and nothing is returned.
def test_add_step_appends_one_step():
    trace = {"name": QUESTION, "steps": []}
    result = add_step(trace, "retrieve", "search bcbs239, k=3", 0.12)
    assert result is None
    assert trace["steps"] == [
        {"kind": "retrieve", "detail": "search bcbs239, k=3", "seconds": 0.12},
    ]


# Proves steps are kept in the order they were added.
def test_add_step_keeps_order():
    trace = {"name": QUESTION, "steps": []}
    add_step(trace, "retrieve", "first", 0.1)
    add_step(trace, "model", "second", 0.2)
    add_step(trace, "other", "third", 0.0)
    assert [s["detail"] for s in trace["steps"]] == ["first", "second", "third"]


# Proves every allowed kind is accepted, and 0 seconds is fine.
@pytest.mark.parametrize("kind", ["retrieve", "model", "tool", "other"])
def test_add_step_accepts_each_kind(kind):
    trace = {"name": QUESTION, "steps": []}
    add_step(trace, kind, "a step", 0)
    assert trace["steps"][0]["kind"] == kind


# Proves any other kind is refused, including a capital letter or empty,
# and the message lists the allowed kinds.
@pytest.mark.parametrize("bad_kind", ["Model", "search", ""])
def test_add_step_rejects_unknown_kind(bad_kind):
    trace = {"name": QUESTION, "steps": []}
    with pytest.raises(ValueError, match="retrieve"):
        add_step(trace, bad_kind, "a step", 0.1)


# Proves negative seconds are refused.
def test_add_step_rejects_negative_seconds():
    trace = {"name": QUESTION, "steps": []}
    with pytest.raises(ValueError):
        add_step(trace, "model", "a step", -0.5)


# Proves a refused step leaves the trace unchanged.
def test_add_step_leaves_trace_unchanged_on_error():
    trace = example_trace()
    with pytest.raises(ValueError):
        add_step(trace, "search", "a step", 0.1)
    with pytest.raises(ValueError):
        add_step(trace, "model", "a step", -1)
    assert trace == example_trace()


# ---------- summarise_trace ----------

# Proves the total time is the sum of every step.
def test_summarise_total_seconds():
    assert summarise_trace(example_trace())["total_seconds"] == 3.63


# Proves the counts per kind, listing only kinds that appear.
def test_summarise_counts():
    assert summarise_trace(example_trace())["counts"] == {
        "retrieve": 1, "model": 2, "tool": 1,
    }


# Proves the slowest step is returned, and on a tie it's the FIRST one.
def test_summarise_slowest_first_on_tie():
    trace = example_trace()
    slowest = summarise_trace(trace)["slowest"]
    assert slowest == {"kind": "model", "detail": "answer prompt", "seconds": 1.75}
    assert slowest is trace["steps"][1]


# Proves the total is rounded to 6 places: 0.1 + 0.2 must give 0.3.
def test_summarise_rounds_total():
    trace = {"name": "rounding", "steps": [
        {"kind": "other", "detail": "a", "seconds": 0.1},
        {"kind": "other", "detail": "b", "seconds": 0.2},
    ]}
    assert summarise_trace(trace)["total_seconds"] == 0.3


# Proves a trace with no steps gives zero, no counts, and no slowest step.
def test_summarise_no_steps():
    assert summarise_trace({"name": QUESTION, "steps": []}) == {
        "total_seconds": 0.0, "counts": {}, "slowest": None,
    }


# ---------- format_trace ----------

# Proves the exact layout: the name, then numbered lines, no newline at the end.
def test_format_trace_layout():
    assert format_trace(example_trace()) == (
        f"{QUESTION}\n"
        "1. [retrieve] search bcbs239, k=3 (0.12 s)\n"
        "2. [model] answer prompt (1.75 s)\n"
        "3. [tool] calculator 5 / 14 (0.01 s)\n"
        "4. [model] final answer (1.75 s)"
    )


# Proves seconds always show two decimal places: 0.5 as 0.50, 2 as 2.00,
# and 12.3456 rounded to 12.35.
def test_format_trace_two_decimals():
    trace = {"name": "timing", "steps": [
        {"kind": "model", "detail": "a", "seconds": 0.5},
        {"kind": "tool", "detail": "b", "seconds": 2},
        {"kind": "other", "detail": "c", "seconds": 12.3456},
    ]}
    assert format_trace(trace) == (
        "timing\n"
        "1. [model] a (0.50 s)\n"
        "2. [tool] b (2.00 s)\n"
        "3. [other] c (12.35 s)"
    )


# Proves a trace with no steps gives the single "no steps" line.
def test_format_trace_no_steps():
    assert format_trace({"name": QUESTION, "steps": []}) == f"{QUESTION}: no steps"
