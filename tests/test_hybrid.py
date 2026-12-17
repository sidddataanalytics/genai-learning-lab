"""Checks for rag_lab.hybrid: keyword_score, keyword_search, reciprocal_rank_fusion.

No network and no model. The passages are short sentences written for
these tests, in the style of the public BCBS 239 paper. The "meaning
search" rankings are typed in by hand, as a real retriever might
return them.

They fail with NotImplementedError until you write the three functions.
"""

import pytest

from rag_lab.hybrid import keyword_score, keyword_search, reciprocal_rank_fusion

PASSAGES = [
    "Banks need accurate risk data.",                # 0
    "BCBS 239 was published in 2013.",               # 1
    "BCBS 239 covers accuracy and timeliness.",      # 2
    "Accuracy matters.",                             # 3
]

# ---------- keyword_score ----------


# Proves a query whose words all appear in the passage scores 1.0.
def test_score_all_words_found():
    assert keyword_score("risk data", "Banks need accurate risk data.") == 1.0


# Proves the score is the share of query words found: 2 of 3 here.
def test_score_partial_match():
    assert keyword_score("BCBS 239 principles", "The BCBS 239 paper.") == pytest.approx(2 / 3)


# Proves case and punctuation are ignored, so a code like "BCBS-239?"
# still matches "bcbs 239".
def test_score_ignores_case_and_punctuation():
    assert keyword_score("BCBS-239?", "see bcbs 239, paragraph 32.") == 1.0


# Proves each distinct query word counts once: "risk risk data" has two
# distinct words, so finding only "risk" scores 1/2, not 2/3.
def test_score_counts_distinct_words():
    assert keyword_score("Risk, risk data?", "Risk reports") == 0.5


# Proves a query word must match a whole word: "risk" isn't found in "risky".
def test_score_matches_whole_words_only():
    assert keyword_score("risk", "A risky business.") == 0.0


# Proves a clause number is found as a word of its own.
def test_score_finds_clause_number():
    assert keyword_score("paragraph 32", "Paragraph 32 sets the rule.") == 1.0


# Proves a query with no words (empty, spaces or only punctuation), or an
# empty passage, scores 0.0 instead of dividing by zero.
@pytest.mark.parametrize("query, passage", [
    ("", "Risk data"),
    ("   ", "Risk data"),
    ("?!", "Risk data"),
    ("risk", ""),
])
def test_score_empty_inputs_give_zero(query, passage):
    result = keyword_score(query, passage)
    assert result == 0.0
    assert type(result) is float


# ---------- keyword_search ----------


# Proves results come best first: passage 2 has all three words, passage
# 1 two, passage 3 one, and passage 0 none ("accurate" isn't "accuracy").
def test_search_best_first_and_zero_left_out():
    assert keyword_search("BCBS 239 accuracy", PASSAGES, k=3) == [2, 1, 3]


# Proves k limits the number of results.
def test_search_respects_k():
    assert keyword_search("BCBS 239 accuracy", PASSAGES, k=1) == [2]


# Proves k larger than the number of matches returns every passage that
# scored above 0, and no more.
def test_search_k_larger_than_matches():
    assert keyword_search("BCBS 239 accuracy", PASSAGES, k=10) == [2, 1, 3]


# Proves ties keep the original order: passages 2 and 3 both contain
# "accuracy" only, so the smaller index comes first.
def test_search_ties_keep_original_order():
    assert keyword_search("accuracy", PASSAGES, k=5) == [2, 3]


# Proves the default k is 3.
def test_search_default_k_is_3():
    passages = ["risk", "risk", "risk", "risk"]
    assert keyword_search("risk", passages) == [0, 1, 2]


# Proves no matches, an empty query or no passages give an empty list.
@pytest.mark.parametrize("query, passages", [
    ("liquidity", PASSAGES),
    ("", PASSAGES),
    ("risk", []),
])
def test_search_nothing_found_gives_empty_list(query, passages):
    assert keyword_search(query, passages) == []


# Proves k below 1 is refused with ValueError.
@pytest.mark.parametrize("bad_k", [0, -1])
def test_search_rejects_bad_k(bad_k):
    with pytest.raises(ValueError):
        keyword_search("risk", PASSAGES, k=bad_k)


# ---------- reciprocal_rank_fusion ----------


# Proves the worked example from the docstring, with k = 60:
#   keyword ranking [2, 0, 1], meaning ranking [0, 3, 2]
#   passage 0: 1/62 + 1/61 = 0.016129 + 0.016393 = 0.032522
#   passage 2: 1/61 + 1/63 = 0.016393 + 0.015873 = 0.032266
#   passage 3: 1/62                              = 0.016129
#   passage 1: 1/63                              = 0.015873
# so the merged order is [0, 2, 3, 1]: the two passages both lists
# found come first.
def test_fusion_worked_example():
    assert reciprocal_rank_fusion([[2, 0, 1], [0, 3, 2]]) == [0, 2, 3, 1]


# Proves a single ranking comes back in the same order.
def test_fusion_single_ranking_unchanged():
    assert reciprocal_rank_fusion([[4, 1, 7]]) == [4, 1, 7]


# Proves a tie goes to the smaller index: in [[1, 0], [0, 1]] both
# passages score 1/61 + 1/62.
def test_fusion_ties_go_to_smaller_index():
    assert reciprocal_rank_fusion([[1, 0], [0, 1]]) == [0, 1]


# Proves k changes the result. Passage 1 is third in both lists; passages
# 0 and 2 are each first in one list only.
#   k = 60: passage 1 gets 2/63 = 0.0317, passages 0 and 2 get 1/61 = 0.0164
#           -> agreement wins: [1, 0, 2, 5, 6]
#   k = 0:  passage 1 gets 2/3 = 0.667, passages 0 and 2 get 1/1 = 1.0
#           -> first places win: [0, 2, 1, 5, 6]
def test_fusion_k_changes_the_result():
    rankings = [[0, 5, 1], [2, 6, 1]]
    assert reciprocal_rank_fusion(rankings, k=60) == [1, 0, 2, 5, 6]
    assert reciprocal_rank_fusion(rankings, k=0) == [0, 2, 1, 5, 6]


# Proves an index repeated in one list counts only once, at its first
# position: [[5, 5], [4]] is the same as [[5], [4]]. Both score 1/61, a
# tie that goes to the smaller index 4. Counting the repeat would give
# passage 5 an extra 1/62 and put it first.
def test_fusion_repeat_in_one_list_counts_once():
    assert reciprocal_rank_fusion([[5, 5], [4]]) == [4, 5]


# Proves no rankings, or only empty ones, give an empty list.
@pytest.mark.parametrize("rankings", [[], [[], []]])
def test_fusion_empty_input(rankings):
    assert reciprocal_rank_fusion(rankings) == []


# Proves k below 0 is refused with ValueError (k = -1 would divide by zero).
def test_fusion_rejects_negative_k():
    with pytest.raises(ValueError):
        reciprocal_rank_fusion([[0, 1]], k=-1)


# ---------- the two together ----------


# Proves the hybrid idea end to end. The question names "BCBS 239", which
# meaning search ranks low; keyword search ranks passage 1 first. Fusing
# with a hand-written meaning ranking [0, 3, 2, 1] gives:
#   keyword ranking [1, 2] (passages 0 and 3 have no exact word match)
#   passage 1: 1/61 + 1/64 = 0.016393 + 0.015625 = 0.032018
#   passage 2: 1/62 + 1/63 = 0.016129 + 0.015873 = 0.032002
#   passage 0:        1/61 = 0.016393
#   passage 3:        1/62 = 0.016129
# -> [1, 2, 0, 3]: the passage citing "BCBS 239" moves to the top.
def test_keyword_and_meaning_rankings_fused():
    keyword_ranking = keyword_search("When was BCBS 239 published?", PASSAGES, k=4)
    meaning_ranking = [0, 3, 2, 1]
    assert keyword_ranking == [1, 2]
    assert reciprocal_rank_fusion([keyword_ranking, meaning_ranking]) == [1, 2, 0, 3]
