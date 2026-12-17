"""Checks for rag_lab.rerank: overlap_score, rerank, diversify.

No network and no model. The passages are short sentences written for
these tests, in the style of the public BCBS 239 paper.

They fail with NotImplementedError until you write the three functions.
"""

import pytest

from rag_lab.rerank import diversify, overlap_score, rerank

# The worked example from rerank's docstring.
QUERY = "risk data accuracy"
CANDIDATES = [
    "Governance of the board.",       # 0  score 0.0
    "Risk data accuracy matters.",    # 1  score 0.75
    "Risk reporting.",                # 2  score 0.25
]

# The worked example from diversify's docstring.
SIMILAR = [
    "Banks must report risk data.",             # 0
    "Banks must report risk data!",             # 1  same words as 0
    "Banks must report risk data quickly.",     # 2  5 of 6 words shared with 0
    "Boards approve the risk framework.",       # 3  shares only "risk" with 0
]

# ---------- overlap_score ----------


# Proves the score is shared words / all distinct words: 2 / 6 here.
def test_score_worked_example():
    score = overlap_score("risk data quality", "Risk data must be accurate.")
    assert score == pytest.approx(2 / 6)


# Proves case and punctuation are ignored, so these two count as the same words.
def test_score_ignores_case_and_punctuation():
    assert overlap_score("Risk data.", "risk, DATA") == 1.0


# Proves texts with no word in common score 0.0.
def test_score_no_shared_words():
    assert overlap_score("risk data", "board approval") == 0.0


# Proves a repeated word counts once: {risk} against {risk} is a full match.
def test_score_counts_each_word_once():
    assert overlap_score("risk risk risk", "risk") == 1.0


# Proves the order of the two texts doesn't change the score.
def test_score_is_symmetric():
    a = "risk data quality"
    b = "Risk data must be accurate."
    assert overlap_score(a, b) == overlap_score(b, a)


# Proves a text with no words (empty, spaces or only punctuation) scores
# 0.0 instead of dividing by zero.
@pytest.mark.parametrize("query, passage", [
    ("", "risk data"),
    ("risk data", ""),
    ("   ", "risk data"),
    ("?!", "risk data"),
    ("", ""),
])
def test_score_no_words_gives_zero(query, passage):
    assert overlap_score(query, passage) == 0.0


# Proves the result is a float, not an int, even for a perfect match.
def test_score_returns_float():
    assert type(overlap_score("risk", "risk")) is float


# ---------- rerank ----------


# Proves passages come back sorted by score, best first (the docstring example).
def test_rerank_worked_example():
    assert rerank(QUERY, CANDIDATES) == [CANDIDATES[1], CANDIDATES[2], CANDIDATES[0]]


# Proves top_n keeps only the best top_n passages.
def test_rerank_top_n():
    assert rerank(QUERY, CANDIDATES, top_n=2) == [CANDIDATES[1], CANDIDATES[2]]


# Proves a top_n larger than the list returns every passage, without an error.
def test_rerank_top_n_larger_than_list():
    assert len(rerank(QUERY, CANDIDATES, top_n=10)) == 3


# Proves ties keep their original order: "risk data" and "data risk" both
# score 0.5, and "risk" (1.0) moves in front of them.
def test_rerank_ties_keep_original_order():
    passages = ["risk data", "data risk", "risk"]
    assert rerank("risk", passages) == ["risk", "risk data", "data risk"]


# Proves the same tie, with the two passages the other way round, also
# keeps their order, so the result is not sorted alphabetically.
def test_rerank_ties_keep_original_order_reversed():
    passages = ["data risk", "risk data", "risk"]
    assert rerank("risk", passages) == ["risk", "data risk", "risk data"]


# Proves the passages list passed in is not changed.
def test_rerank_does_not_change_input():
    passages = list(CANDIDATES)
    rerank(QUERY, passages)
    assert passages == CANDIDATES


# Proves an empty list of passages gives an empty list.
def test_rerank_empty_list():
    assert rerank(QUERY, []) == []


# Proves top_n smaller than 1 is rejected with ValueError.
@pytest.mark.parametrize("bad_top_n", [0, -1])
def test_rerank_rejects_top_n_below_one(bad_top_n):
    with pytest.raises(ValueError):
        rerank(QUERY, CANDIDATES, top_n=bad_top_n)


# ---------- diversify ----------


# Proves near-duplicates are dropped with the default max_similarity of 0.8:
# 1 (score 1.0) and 2 (score 0.833) go, 3 (score 0.111) stays.
def test_diversify_worked_example():
    assert diversify(SIMILAR) == [SIMILAR[0], SIMILAR[3]]


# Proves a higher max_similarity keeps more: at 0.9, passage 2 (0.833) stays.
def test_diversify_higher_threshold_keeps_more():
    assert diversify(SIMILAR, max_similarity=0.9) == [SIMILAR[0], SIMILAR[2], SIMILAR[3]]


# Proves a score exactly equal to max_similarity is dropped ("at least"):
# "risk data" and "risk" score exactly 1 / 2 = 0.5.
def test_diversify_drops_score_equal_to_threshold():
    assert diversify(["risk data", "risk"], max_similarity=0.5) == ["risk data"]


# Proves each passage is compared with ALL kept passages, not only the
# last one: the third repeats the first, not the second.
def test_diversify_compares_with_every_kept_passage():
    passages = ["risk data", "board approval", "Risk data!"]
    assert diversify(passages) == ["risk data", "board approval"]


# Proves dropped passages are not compared against. With 0.5:
# "risk data quality" is dropped (2/3 with the first), and "data quality
# checks" is kept: 0.25 with the first, although it scores 0.5 with the
# dropped one.
def test_diversify_ignores_dropped_passages():
    passages = ["risk data", "risk data quality", "data quality checks"]
    assert diversify(passages, max_similarity=0.5) == ["risk data", "data quality checks"]


# Proves max_similarity 1.0 is allowed and drops only exact word-set copies.
def test_diversify_threshold_one_drops_only_exact_copies():
    passages = ["Risk data.", "risk DATA", "risk data quality"]
    assert diversify(passages, max_similarity=1.0) == ["Risk data.", "risk data quality"]


# Proves passages with no words are never treated as duplicates
# (they score 0.0 with everything).
def test_diversify_keeps_passages_with_no_words():
    assert diversify(["", "", "risk"]) == ["", "", "risk"]


# Proves the passages list passed in is not changed.
def test_diversify_does_not_change_input():
    passages = list(SIMILAR)
    diversify(passages)
    assert passages == SIMILAR


# Proves an empty list of passages gives an empty list.
def test_diversify_empty_list():
    assert diversify([]) == []


# Proves max_similarity must be above 0 and at most 1.
@pytest.mark.parametrize("bad", [0, 0.0, -0.1, 1.01, 2])
def test_diversify_rejects_bad_max_similarity(bad):
    with pytest.raises(ValueError):
        diversify(SIMILAR, max_similarity=bad)


# ---------- together ----------


# Proves the two work as a pipeline: rerank puts the best copy first, so
# diversify keeps that one and drops the weaker near-duplicate.
def test_rerank_then_diversify():
    passages = [
        "Boards approve the risk framework.",     # score 1/9 = 0.111
        "Banks report risk data.",                # score 4/5 = 0.8
        "Banks report risk data accurately.",     # score 5/5 = 1.0: the best
    ]
    query = "banks report risk data accurately"
    best_first = rerank(query, passages)
    assert diversify(best_first) == [passages[2], passages[0]]
