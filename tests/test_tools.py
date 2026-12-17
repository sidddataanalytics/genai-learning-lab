"""Checks for rag_lab.tools. No network, no model.

The calculator and search_documents tests fail with NotImplementedError
until you write those functions.
"""

import builtins

import pytest

from rag_lab.tools import TOOLS, calculator, search_documents


# Proves the calculator gives the right answers, following normal
# arithmetic rules (multiply before add, brackets first, minus sign).
@pytest.mark.parametrize("expression, expected", [
    ("2 + 3", "5"),
    ("2 + 3 * 4", "14"),
    ("(2 + 3) * 4", "20"),
    ("7 / 2", "3.5"),
    ("-3 + 5", "2"),
    ("1.5 * 2", "3.0"),
])
def test_calculator_answers(expression, expected):
    assert calculator(expression) == expected


# Proves unsafe, unsupported or broken input is refused with ValueError
# instead of being run: Python code, power (**), letters, empty text,
# an unfinished expression, and dividing by zero.
@pytest.mark.parametrize("bad", [
    "__import__('os')",
    "2 ** 3",
    "abc",
    "",
    "2 +",
    "1 / 0",
])
def test_calculator_rejects_bad_input(bad):
    with pytest.raises(ValueError):
        calculator(bad)


# Proves search results are numbered and separated by a blank line.
def test_search_documents_numbers_results():
    result = search_documents("governance", lambda q: ["First passage", "Second passage"])
    assert result == "[1] First passage\n\n[2] Second passage"


# Proves the query is handed to search_fn exactly once, unchanged.
def test_search_documents_calls_search_fn_once():
    calls = []

    def recording_search(query):
        calls.append(query)
        return ["A passage"]

    search_documents("risk data", recording_search)
    assert calls == ["risk data"]


# Proves an empty result list gives a clear message, not an empty string.
def test_search_documents_no_results():
    assert search_documents("anything", lambda q: []) == "No matching documents found."


# Proves both tools are described for the model.
# (This one already passes: TOOLS is data, not a function.)
def test_tools_describes_both_tools():
    assert set(TOOLS) == {"calculator", "search_documents"}
    assert all(isinstance(d, str) and d for d in TOOLS.values())


# Proves the calculator never hands the text to Python's eval(): it still
# answers when eval is replaced by a function that fails.
def test_calculator_does_not_use_eval(monkeypatch):
    def no_eval(*args, **kwargs):
        raise AssertionError("calculator must not use eval()")

    monkeypatch.setattr(builtins, "eval", no_eval)
    assert calculator("2 + 3") == "5"


# Proves a chain of - or / is worked out left to right:
# (8 - 2) - 1, not 8 - (2 - 1).
@pytest.mark.parametrize("expression, expected", [
    ("8 - 2 - 1", "5"),
    ("8 / 4 / 2", "1.0"),
])
def test_calculator_works_left_to_right(expression, expected):
    assert calculator(expression) == expected


# Proves two numbers with only a space between them are refused, instead
# of being read as one number (23).
def test_calculator_rejects_numbers_separated_by_space():
    with pytest.raises(ValueError):
        calculator("2 3")


# Proves the query reaches search_fn exactly as given: capitals and extra
# spaces are not changed.
def test_search_documents_passes_query_unchanged():
    calls = []

    def recording_search(query):
        calls.append(query)
        return ["A passage"]

    search_documents("  Risk DATA ", recording_search)
    assert calls == ["  Risk DATA "]
