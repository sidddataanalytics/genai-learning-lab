"""Checks for the fictional handbook in examples/handbook/.

These test the DATA, not code: the pages and the question set. They
already pass. If you edit a page or a question and one fails, the
corpus no longer does its job (for example, a phrase now appears on two
pages, so a question has no single right page).

Everything is read from local files. No network, no model.
"""

import json
import re
from pathlib import Path

import pytest

HANDBOOK = Path(__file__).resolve().parent.parent / "examples" / "handbook"
PAGE_NUMBERS = range(1, 11)
REQUIRED_KEYS = ("question", "expected_source", "expected_page", "expected_phrase")


def read_page(number):
    """The text of page `number` (1 to 10)."""
    return (HANDBOOK / f"page_{number:02d}.txt").read_text(encoding="utf-8")


def load_questions():
    return json.loads((HANDBOOK / "questions.json").read_text(encoding="utf-8"))


QUESTIONS = load_questions()


# Proves the handbook has exactly 10 pages, named page_01.txt to page_10.txt.
def test_exactly_ten_pages():
    names = sorted(p.name for p in HANDBOOK.glob("page_*.txt"))
    assert names == [f"page_{n:02d}.txt" for n in PAGE_NUMBERS]


# Proves every page is between 150 and 250 words long.
@pytest.mark.parametrize("number", PAGE_NUMBERS)
def test_page_word_count(number):
    words = len(read_page(number).split())
    assert 150 <= words <= 250, f"page {number} has {words} words"


# Proves the first line of every page says the handbook is fictional.
@pytest.mark.parametrize("number", PAGE_NUMBERS)
def test_page_says_fictional_on_first_line(number):
    first_line = read_page(number).splitlines()[0]
    assert "fictional" in first_line.lower()


# Proves there are 20 questions, and each has all four required keys.
def test_questions_have_four_keys():
    assert len(QUESTIONS) == 20
    for item in QUESTIONS:
        missing = [key for key in REQUIRED_KEYS if key not in item]
        assert not missing, f"{item.get('question')!r} is missing {missing}"


# Proves every item names the handbook, and its page is a whole number
# from 1 to 10 (not text such as "7", and not a bool).
def test_questions_source_and_page_are_valid():
    for item in QUESTIONS:
        assert item["expected_source"] == "example-handbook"
        page = item["expected_page"]
        assert type(page) is int and page in PAGE_NUMBERS, item["question"]


# Proves each expected_phrase appears, exactly as written, on its
# expected page.
@pytest.mark.parametrize("item", QUESTIONS, ids=lambda item: item["question"][:40])
def test_phrase_is_on_expected_page(item):
    assert item["expected_phrase"] in read_page(item["expected_page"])


# Proves each expected_phrase appears on NO other page (ignoring capitals),
# so every question has one single right page.
@pytest.mark.parametrize("item", QUESTIONS, ids=lambda item: item["question"][:40])
def test_phrase_is_on_no_other_page(item):
    phrase = item["expected_phrase"].lower()
    others = [n for n in PAGE_NUMBERS
              if n != item["expected_page"] and phrase in read_page(n).lower()]
    assert others == [], f"also found on pages {others}"


# Proves the 20 questions are all different, ignoring capitals and spacing.
def test_questions_are_all_different():
    normalised = [re.sub(r"\s+", " ", q["question"]).strip().lower() for q in QUESTIONS]
    assert len(set(normalised)) == len(normalised)


# Proves no question simply quotes its answer phrase, so search can't
# score a hit just by matching the copied words.
def test_questions_do_not_quote_their_phrase():
    for item in QUESTIONS:
        assert item["expected_phrase"].lower() not in item["question"].lower(), item["question"]
