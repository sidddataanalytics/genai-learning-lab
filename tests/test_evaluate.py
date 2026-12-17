"""Checks for rag_lab.evaluate. No network and no models.

search_fn is always a fake that returns prepared labels, and question
files are written to pytest's temporary folder (tmp_path).
They fail with NotImplementedError until you write the functions.
"""

import json
from pathlib import Path

import pytest

from rag_lab.evaluate import evaluate, hit_at_k, load_questions, reciprocal_rank

def make_items():
    """Three test questions, built fresh each time so no test can change
    another test's copy."""
    return [
        {"question": "Question A?", "expected_source": "doc", "expected_page": 1},
        {"question": "Question B?", "expected_source": "doc", "expected_page": 2},
        {"question": "Question C?", "expected_source": "doc", "expected_page": 3},
    ]


# What the fake search returns for each question, best first.
# A: right label 1st.  B: right label 2nd.  C: right label missing.
RESULTS = {
    "Question A?": ["doc p.1", "doc p.5", "doc p.6"],
    "Question B?": ["doc p.4", "doc p.2", "doc p.6"],
    "Question C?": ["doc p.4", "doc p.5", "doc p.6"],
}


def fake_search(question):
    return list(RESULTS[question])


def write_json(tmp_path, data):
    path = tmp_path / "questions.json"
    path.write_text(json.dumps(data))
    return path


# ---------- load_questions ----------

# Proves a valid file is read into the same list of dictionaries, in order.
def test_load_questions_reads_items(tmp_path):
    assert load_questions(write_json(tmp_path, make_items())) == make_items()


# Proves each of the three keys is required, and the error names the missing one.
@pytest.mark.parametrize("key", ["question", "expected_source", "expected_page"])
def test_load_questions_missing_key_raises(tmp_path, key):
    good, item = make_items()[:2]
    del item[key]
    with pytest.raises(ValueError, match=key):
        load_questions(write_json(tmp_path, [good, item]))


# Proves a file holding an empty list is rejected.
def test_load_questions_empty_list_raises(tmp_path):
    with pytest.raises(ValueError):
        load_questions(write_json(tmp_path, []))


# Proves a completely empty file is rejected with ValueError.
def test_load_questions_empty_file_raises(tmp_path):
    path = tmp_path / "questions.json"
    path.write_text("")
    with pytest.raises(ValueError):
        load_questions(path)


# Proves extra keys such as "note" are allowed and kept.
def test_load_questions_keeps_extra_keys(tmp_path):
    item = dict(make_items()[0], note="written from page 1")
    assert load_questions(write_json(tmp_path, [item])) == [item]


# Proves the example file in data/eval/ has the right format.
def test_example_questions_file_is_valid():
    project_root = Path(__file__).parent.parent  # tests/ -> project folder
    items = load_questions(project_root / "data/eval/questions_example.json")
    assert len(items) == 3


# ---------- hit_at_k ----------

# Proves a label within the first k counts as a hit, and one after k doesn't.
def test_hit_at_k_inside_and_outside():
    retrieved = ["doc p.2", "doc p.7", "doc p.9"]
    assert hit_at_k(retrieved, "doc p.7", 3) is True
    assert hit_at_k(retrieved, "doc p.7", 1) is False


# Proves position k itself still counts (the classic off-by-one edge).
def test_hit_at_k_at_exactly_k():
    assert hit_at_k(["doc p.1", "doc p.2", "doc p.3"], "doc p.3", 3) is True


# Proves a label that isn't there, or an empty list, gives False.
def test_hit_at_k_absent_or_empty():
    assert hit_at_k(["doc p.1"], "doc p.9", 3) is False
    assert hit_at_k([], "doc p.9", 3) is False


# Proves k larger than the list just means the whole list counts.
def test_hit_at_k_k_larger_than_list():
    assert hit_at_k(["doc p.1", "doc p.2"], "doc p.2", 10) is True


# Proves labels must match exactly: "p.1" is not found inside "p.12".
def test_hit_at_k_needs_exact_match():
    assert hit_at_k(["doc p.12"], "doc p.1", 3) is False


# Proves k below 1 is rejected.
@pytest.mark.parametrize("bad_k", [0, -1])
def test_hit_at_k_rejects_k_below_one(bad_k):
    with pytest.raises(ValueError):
        hit_at_k(["doc p.1"], "doc p.1", bad_k)


# ---------- reciprocal_rank ----------

# Proves the score is 1 / position, with positions starting at 1.
@pytest.mark.parametrize("position, expected", [(1, 1.0), (2, 0.5), (3, 1 / 3), (4, 0.25)])
def test_reciprocal_rank_by_position(position, expected):
    retrieved = ["doc p.9"] * 5
    retrieved[position - 1] = "doc p.7"
    assert reciprocal_rank(retrieved, "doc p.7") == pytest.approx(expected)


# Proves a missing label, or an empty list, scores 0.0 as a float.
def test_reciprocal_rank_absent_is_zero_float():
    for retrieved in (["doc p.1", "doc p.2"], []):
        score = reciprocal_rank(retrieved, "doc p.7")
        assert score == 0.0
        assert isinstance(score, float)


# Proves only the FIRST match counts when a label appears twice.
def test_reciprocal_rank_uses_first_match():
    assert reciprocal_rank(["doc p.1", "doc p.7", "doc p.7"], "doc p.7") == pytest.approx(0.5)


# Proves labels must match exactly here too.
def test_reciprocal_rank_needs_exact_match():
    assert reciprocal_rank(["doc p.12"], "doc p.1") == 0.0


# ---------- evaluate ----------

# Proves the worked example from the docstring: two hits out of three,
# reciprocal ranks 1.0, 0.5 and 0.0, and question C as the only miss.
def test_evaluate_worked_example():
    result = evaluate(make_items(), fake_search, k=3)
    assert result["hit_rate"] == pytest.approx(2 / 3)
    assert result["mrr"] == pytest.approx(0.5)
    assert result["misses"] == [make_items()[2]]


# Proves the result has exactly the three documented keys.
def test_evaluate_returns_three_keys():
    assert set(evaluate(make_items(), fake_search)) == {"hit_rate", "mrr", "misses"}


# Proves the expected label is built as "<source> p.<page>".
def test_evaluate_builds_label_from_source_and_page():
    item = {"question": "Q?", "expected_source": "bcbs239", "expected_page": 7}
    result = evaluate([item], lambda q: ["bcbs239 p.7"])
    assert result["hit_rate"] == 1.0
    assert result["mrr"] == 1.0


# Proves only the top k results count for BOTH scores: a right label in
# 4th place is a miss and adds 0.0 to the mrr when k is 3.
def test_evaluate_ignores_results_after_k():
    item = {"question": "Q?", "expected_source": "doc", "expected_page": 7}
    results = ["doc p.1", "doc p.2", "doc p.3", "doc p.7"]
    result = evaluate([item], lambda q: results, k=3)
    assert result["hit_rate"] == 0.0
    assert result["mrr"] == 0.0
    assert result["misses"] == [item]


# Proves the default k is 3: 3rd place counts, 4th doesn't.
def test_evaluate_default_k_is_three():
    third = {"question": "third?", "expected_source": "doc", "expected_page": 3}
    fourth = {"question": "fourth?", "expected_source": "doc", "expected_page": 4}
    results = ["doc p.1", "doc p.2", "doc p.3", "doc p.4"]
    result = evaluate([third, fourth], lambda q: results)
    assert result["hit_rate"] == pytest.approx(0.5)
    assert result["misses"] == [fourth]


# Proves search_fn is called once per question, with the question text, in order.
def test_evaluate_calls_search_fn_once_per_question():
    calls = []

    def recording_search(question):
        calls.append(question)
        return fake_search(question)

    evaluate(make_items(), recording_search)
    assert calls == ["Question A?", "Question B?", "Question C?"]


# Proves the questions list and its items are left unchanged.
def test_evaluate_does_not_change_questions():
    questions = make_items()
    evaluate(questions, fake_search)
    assert questions == make_items()


# Proves an empty question list is rejected (an average of nothing has no meaning).
def test_evaluate_empty_questions_raises():
    with pytest.raises(ValueError):
        evaluate([], fake_search)


# Proves k below 1 is rejected by evaluate too.
def test_evaluate_rejects_k_below_one():
    with pytest.raises(ValueError):
        evaluate(make_items(), fake_search, k=0)
