"""Checks for rag_lab.answer: build_prompt, format_answer, answer_question.

No real model is used. FakeLLM plays the model's part: it returns one
prepared reply and records every prompt it was given. No network, no
API key.

They fail with NotImplementedError until you write the three functions.
"""

import pytest

from rag_lab.answer import answer_question, build_prompt, format_answer

# Short made-up passages in the style of a public banking document.
PASSAGES = [
    "Banks should have strong governance over risk data.",
    "Risk data should be accurate and reliable.",
    "Risk reports should be distributed to the right people.",
]


class FakeLLM:
    """A fake model that always gives the same reply and records each prompt."""

    def __init__(self, reply):
        self.reply = reply
        self.prompts = []

    def __call__(self, prompt):
        self.prompts.append(prompt)
        return self.reply


# ---------- build_prompt ----------

# Proves each passage appears with its number, [1] first, in the order given.
def test_prompt_numbers_passages_in_order():
    prompt = build_prompt("What about accuracy?", PASSAGES)
    first = prompt.index(f"[1] {PASSAGES[0]}")
    second = prompt.index(f"[2] {PASSAGES[1]}")
    third = prompt.index(f"[3] {PASSAGES[2]}")
    assert first < second < third


# Proves the question itself is in the prompt.
def test_prompt_contains_question():
    prompt = build_prompt("What about accuracy?", PASSAGES)
    assert "What about accuracy?" in prompt


# Proves the model is told to use only the passages, and what to say
# when they don't hold the answer.
def test_prompt_says_answer_only_from_sources():
    prompt = build_prompt("What about accuracy?", PASSAGES)
    assert "only" in prompt.lower()
    assert "not found in the sources" in prompt


# Proves an empty question, or one of only spaces, is refused.
@pytest.mark.parametrize("bad", ["", "   "])
def test_prompt_rejects_empty_question(bad):
    with pytest.raises(ValueError):
        build_prompt(bad, PASSAGES)


# Proves that with no passages the prompt says there is no source text,
# numbers nothing, and still gives the "not found" instruction.
def test_prompt_with_no_passages():
    prompt = build_prompt("What about accuracy?", [])
    assert "no source text" in prompt.lower()
    assert "[1]" not in prompt
    assert "not found in the sources" in prompt


# ---------- format_answer ----------

# Proves the exact layout: answer, blank line, "Sources:", one cited passage.
def test_format_lists_cited_passage():
    result = format_answer("It must be accurate [2].", PASSAGES)
    assert result == (
        "It must be accurate [2].\n\nSources:\n"
        f"[2] {PASSAGES[1]}"
    )


# Proves only cited passages are listed: [2] is not cited, so it's left out.
def test_format_lists_only_cited_passages():
    result = format_answer("Governance [1] and reporting [3].", PASSAGES)
    assert f"[1] {PASSAGES[0]}" in result
    assert f"[3] {PASSAGES[2]}" in result
    assert PASSAGES[1] not in result


# Proves sources keep the original passage order, not the order cited,
# and a passage cited twice is listed once.
def test_format_keeps_original_order_without_repeats():
    result = format_answer("See [3], then [1], and [3] again.", PASSAGES)
    assert result.endswith(
        "Sources:\n"
        f"[1] {PASSAGES[0]}\n"
        f"[3] {PASSAGES[2]}"
    )


# Proves numbers with no matching passage ([0], [9]) are ignored.
def test_format_ignores_numbers_that_do_not_exist():
    result = format_answer("Claims [0], [2] and [9].", PASSAGES)
    assert result == (
        "Claims [0], [2] and [9].\n\nSources:\n"
        f"[2] {PASSAGES[1]}"
    )


# Proves an answer that cites nothing valid says so, instead of listing
# passages it didn't use.
def test_format_with_nothing_cited():
    result = format_answer("not found in the sources", PASSAGES)
    assert result == "not found in the sources\n\nSources: none cited"


# ---------- answer_question ----------

# Proves llm is called exactly once, with exactly build_prompt's text.
def test_calls_llm_once_with_built_prompt():
    llm = FakeLLM("It must be accurate [2].")
    answer_question("What about accuracy?", PASSAGES, llm)
    assert llm.prompts == [build_prompt("What about accuracy?", PASSAGES)]


# Proves the return value is format_answer applied to the model's reply.
def test_returns_formatted_answer():
    llm = FakeLLM("It must be accurate [2].")
    result = answer_question("What about accuracy?", PASSAGES, llm)
    assert result == format_answer("It must be accurate [2].", PASSAGES)


# Proves an empty question is refused before the model is ever called,
# so no (possibly paid) call is wasted.
def test_empty_question_never_calls_llm():
    llm = FakeLLM("anything")
    with pytest.raises(ValueError):
        answer_question("", PASSAGES, llm)
    assert llm.prompts == []
