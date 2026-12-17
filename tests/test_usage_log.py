"""Checks for rag_lab.usage_log. No network, no model, no API key.

The prices below are MADE-UP EXAMPLES, chosen so the arithmetic is easy
to check by hand. They are not the real price of any model.

They fail with NotImplementedError until you write the four functions.
"""

import pytest

from rag_lab.usage_log import check_budget, cost_of, record_call, total_by

# MADE-UP EXAMPLE prices, per million tokens. Not real prices.
EXAMPLE_PRICES = {
    "example-small": {"input": 0.50, "output": 1.50},
    "example-large": {"input": 3.00, "output": 15.00},
    "example-tiny": {"input": 0.10, "output": 0.00},
}


def example_log():
    """Three calls whose costs are easy to work out by hand.

    answer, example-small, 1000 in, 200 out:  0.0005 + 0.0003 = 0.0008
    embed,  example-small, 4000 in,   0 out:  0.002  + 0      = 0.002
    answer, example-large, 2000 in, 500 out:  0.006  + 0.0075 = 0.0135
    Total: 0.0163
    """
    return [
        {"day": "2026-12-01", "task": "answer", "model": "example-small",
         "input_tokens": 1000, "output_tokens": 200},
        {"day": "2026-12-01", "task": "embed", "model": "example-small",
         "input_tokens": 4000, "output_tokens": 0},
        {"day": "2026-12-02", "task": "answer", "model": "example-large",
         "input_tokens": 2000, "output_tokens": 500},
    ]


# ---------- record_call ----------

# Proves one record is appended with exactly the five expected keys,
# and that nothing is returned.
def test_record_call_appends_one_record():
    log = []
    result = record_call(log, "answer", "example-small", 1000, 200, "2026-12-01")
    assert result is None
    assert log == [
        {"day": "2026-12-01", "task": "answer", "model": "example-small",
         "input_tokens": 1000, "output_tokens": 200},
    ]


# Proves new records go after existing ones (the log is a ledger).
def test_record_call_appends_in_order():
    log = []
    record_call(log, "answer", "example-small", 1, 1, "2026-12-01")
    record_call(log, "embed", "example-small", 2, 0, "2026-12-02")
    assert [r["task"] for r in log] == ["answer", "embed"]


# Proves zero tokens are allowed (an embedding call writes no text).
def test_record_call_allows_zero_tokens():
    log = []
    record_call(log, "embed", "example-small", 0, 0, "2026-12-01")
    assert log[0]["input_tokens"] == 0
    assert log[0]["output_tokens"] == 0


# Proves an empty or spaces-only task is refused.
@pytest.mark.parametrize("bad_task", ["", "   "])
def test_record_call_rejects_empty_task(bad_task):
    with pytest.raises(ValueError):
        record_call([], bad_task, "example-small", 1, 1, "2026-12-01")


# Proves negative token counts are refused, input or output.
@pytest.mark.parametrize("input_tokens, output_tokens", [(-1, 0), (0, -1)])
def test_record_call_rejects_negative_tokens(input_tokens, output_tokens):
    with pytest.raises(ValueError):
        record_call([], "answer", "example-small",
                    input_tokens, output_tokens, "2026-12-01")


# Proves day must be exactly YYYY-MM-DD and a real date: wrong order,
# wrong separator, no dashes, an impossible date, and empty are refused.
@pytest.mark.parametrize("bad_day", [
    "17-12-2026", "2026/12/17", "20261217", "2026-02-30", "2026-12-1", "",
])
def test_record_call_rejects_bad_day(bad_day):
    with pytest.raises(ValueError):
        record_call([], "answer", "example-small", 1, 1, bad_day)


# Proves a refused call leaves the log unchanged, so no bad record gets in.
def test_record_call_leaves_log_unchanged_on_error():
    log = example_log()
    before = example_log()
    with pytest.raises(ValueError):
        record_call(log, "answer", "example-small", -5, 1, "2026-12-03")
    assert log == before


# ---------- cost_of ----------

# Proves the price-per-million formula, input and output priced separately.
def test_cost_of_one_record():
    record = example_log()[0]
    assert cost_of(record, EXAMPLE_PRICES) == pytest.approx(0.0008)


# Proves a record with no output tokens costs only its input.
def test_cost_of_input_only():
    record = example_log()[1]
    assert cost_of(record, EXAMPLE_PRICES) == pytest.approx(0.002)


# Proves an unknown model raises KeyError whose message names the model.
def test_cost_of_unknown_model():
    record = {"day": "2026-12-01", "task": "answer", "model": "example-huge",
              "input_tokens": 1, "output_tokens": 1}
    with pytest.raises(KeyError) as excinfo:
        cost_of(record, EXAMPLE_PRICES)
    assert "example-huge" in str(excinfo.value)


# ---------- total_by ----------

# Proves totals grouped by day.
def test_total_by_day():
    assert total_by(example_log(), EXAMPLE_PRICES, "day") == {
        "2026-12-01": 0.0028, "2026-12-02": 0.0135,
    }


# Proves totals grouped by task.
def test_total_by_task():
    assert total_by(example_log(), EXAMPLE_PRICES, "task") == {
        "answer": 0.0143, "embed": 0.002,
    }


# Proves totals grouped by model.
def test_total_by_model():
    assert total_by(example_log(), EXAMPLE_PRICES, "model") == {
        "example-small": 0.0028, "example-large": 0.0135,
    }


# Proves totals are rounded to 6 decimal places: three calls costing 0.1
# each add up to 0.30000000000000004 as floats, and must come back as 0.3.
def test_total_by_rounds_to_six_places():
    log = [
        {"day": "2026-12-03", "task": "embed", "model": "example-tiny",
         "input_tokens": 1_000_000, "output_tokens": 0}
        for _ in range(3)
    ]
    assert total_by(log, EXAMPLE_PRICES, "day") == {"2026-12-03": 0.3}


# Proves any key other than day, task or model is refused, even with an
# empty log.
@pytest.mark.parametrize("bad_key", ["week", "Day", ""])
def test_total_by_rejects_other_keys(bad_key):
    with pytest.raises(ValueError):
        total_by([], EXAMPLE_PRICES, bad_key)


# Proves an empty log gives an empty result, not an error.
def test_total_by_empty_log():
    assert total_by([], EXAMPLE_PRICES, "task") == {}


# ---------- check_budget ----------

# Proves the three keys when under budget.
def test_check_budget_under():
    assert check_budget(example_log(), EXAMPLE_PRICES, 0.02) == {
        "spent": 0.0163, "remaining": 0.0037, "over_budget": False,
    }


# Proves over budget gives True and a negative remaining.
def test_check_budget_over():
    assert check_budget(example_log(), EXAMPLE_PRICES, 0.01) == {
        "spent": 0.0163, "remaining": -0.0063, "over_budget": True,
    }


# Proves spending exactly the budget is not "over" (strictly above only).
def test_check_budget_exactly_at_budget():
    result = check_budget(example_log(), EXAMPLE_PRICES, 0.0163)
    assert result["over_budget"] is False
    assert result["remaining"] == 0.0


# Proves an empty log has spent nothing and the whole budget remains.
def test_check_budget_empty_log():
    assert check_budget([], EXAMPLE_PRICES, 5.0) == {
        "spent": 0.0, "remaining": 5.0, "over_budget": False,
    }
