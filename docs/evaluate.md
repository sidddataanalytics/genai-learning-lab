# Evaluating retrieval: is the right passage being found?

Everything after retrieval depends on it. If `search` returns the wrong passages, the language model answers from the wrong text, however good the model is. This step measures retrieval with a small set of test questions whose right answer you already know.

```
data/eval/questions.json ─► load_questions ─► questions
each question ─► search_fn ─► result labels, best first ─► hit_at_k, reciprocal_rank
all scores ─► evaluate ─► {"hit_rate", "mrr", "misses"}
```

Everything is in `src/rag_lab/evaluate.py`, with no logic yet: each function only says `raise NotImplementedError`. You write the code; `tests/test_evaluate.py` tells you when it's right.

---

## Why measure retrieval at all?

| | |
|---|---|
| **Plain meaning** | Ask the retriever questions you already know the answers to, and count how often it finds the right page. |
| **AS400 analogy** | A regression test pack: a fixed set of test transactions with known correct results, run after every program change. If the count of correct results drops, the change broke something. |
| **Alteryx analogy** | Running the workflow over a test file with an "expected" column, then a Formula tool comparing actual to expected, and a Summarize tool counting the matches. |

Without a number, "it seems to work" means "it worked on the two questions I tried". With a number, you can change one thing (the chunk size, the overlap, `k`, the embedding model) and see whether retrieval got better or worse. That's how the tuning questions in [chunking_embeddings.md](chunking_embeddings.md) get answered.

This step measures **retrieval only**, not the final answer. Checking answers is harder and comes later. If retrieval scores badly, there's no point tuning the answer step yet.

---

## The two scores

### Hit rate (hit at k)

**For each question: is the right page anywhere in the top k results?** Yes counts 1, no counts 0. The hit rate is the average over all questions.

Worked example, `k = 3`, four questions:

| Question | Results, best first | Right page | In top 3? |
|---|---|---|---|
| A | p.7, p.3, p.9 | p.7 | yes → 1 |
| B | p.2, p.5, p.4 | p.5 | yes → 1 |
| C | p.1, p.2, p.8 | p.6 | no → 0 |
| D | p.4, p.6, p.3 | p.3 | yes → 1 |

Hit rate = (1 + 1 + 0 + 1) / 4 = **0.75**: three questions in four found their page in the top 3.

AS400 picture: the share of test transactions that posted to the right account.

### Mean reciprocal rank (MRR)

Hit rate says *whether* the right page was found, not *how high*. The passages at the top matter most, because the language model leans on them most. **Reciprocal rank** scores the position: 1 divided by the position of the first match.

| Position of the right page | Reciprocal rank |
|---|---|
| 1st | 1/1 = 1.0 |
| 2nd | 1/2 = 0.5 |
| 3rd | 1/3 ≈ 0.33 |
| not in the top k | 0.0 |

For the same four questions: A is 1st (1.0), B is 2nd (0.5), C is missing (0.0) and D is 3rd (0.33).

MRR = (1.0 + 0.5 + 0.0 + 0.33) / 4 ≈ **0.46**.

AS400 picture: an inquiry screen with a results subfile. The right record on line 1 is perfect. On line 3, the user has to look down, and the score drops. Alteryx picture: a Formula tool computing `1 / position` for each row, then a Summarize tool averaging it.

### Reading the two together

- **High hit rate, low MRR:** the right page is usually found but not near the top. Better ranking would help.
- **Low hit rate:** the right page often isn't found at all. Look at the `misses` list and ask why. Common reasons: the chunk is too small or too large, the question uses very different words, or the page number in the question is wrong.
- Both scores run from 0.0 (never) to 1.0 (always first). With only 10 to 20 questions, one question moves the hit rate by 5 to 10 points, so don't read too much into small changes.

---

## Labels: how a result says where it came from

`evaluate` compares **labels**, not passage texts. A label names the document and page, in the form `<document name> p.<page>`, for example `bcbs239 p.7`.

- The document name is the `name` in `data_sources.json`.
- The page number comes from the `--- page N ---` markers that the download step writes, counting from 1. **It is not the page number printed on the page itself.** In a PDF, the printed page numbers often differ from the page count, because the cover and contents pages come first. Always check against `data/processed/bcbs239.txt`.

Today `retriever.search` returns passage **texts**, not labels. To evaluate the real retriever, each chunk must keep its document name and page (that's ROADMAP item "Keep the source with each chunk"), and `search_fn` must return those labels. Until then, the tests use a fake `search_fn`, so you can build and check `evaluate` now.

---

## Writing good test questions

`data/eval/questions_example.json` holds **three fictional placeholder items** about a made-up "Example Data Handbook", only to show the format. Every question starts with "FICTIONAL EXAMPLE", and the document doesn't exist.

**You will write the real questions yourself, from the BCBS 239 text**, in a new file such as `data/eval/questions.json`. Read `data/processed/bcbs239.txt`, find a fact, and note the page marker it's under. Some guidelines:

1. **One fact per question**, with one clear page where the answer is. If the answer is spread over several pages, pick the main one, or leave that question out.
2. **Use your own words.** If you copy a sentence from the document and ask about it, the retriever finds it trivially and the score flatters it. Real users don't quote the document. Ask "How fast must banks produce risk figures in a crisis?", not a sentence lifted from the text.
3. **Cover the whole document**: governance, data architecture, accuracy, completeness, timeliness, reporting, supervision. Not ten questions about the same page.
4. **Include a few hard ones**: questions that use a synonym, or that need a detail rather than a headline.
5. **10 to 20 questions is enough** to start. Add more over time, especially when you find a question the system gets wrong.
6. **Double-check each page number** against the `--- page N ---` marker. A wrong expected page looks exactly like a retrieval failure.
7. **Freeze them before tuning.** Write the questions first, then change chunk sizes. If you adjust the questions to fit the results, the score stops meaning anything. That's the same discipline as not editing the regression test pack to make a failing program pass.
8. **Keep quotes short.** Questions in your own words are fine to commit. Don't paste long passages into the file: the BIS terms allow only limited extracts (see `licence_note` in `data_sources.json`).

You can add a `"note"` to any item, for example the sentence the question is based on in your own words. `load_questions` keeps extra keys.

---

## The rules your code must follow

These are in the docstrings and checked by `tests/test_evaluate.py`:

- `load_questions`: every item needs `question`, `expected_source` and `expected_page`. A missing key raises `ValueError` naming that key. An empty file or an empty list raises `ValueError`. Extra keys are kept.
- `hit_at_k`: `k < 1` raises `ValueError`. Labels match **exactly**: `bcbs239 p.1` is not a match for `bcbs239 p.12`.
- `reciprocal_rank`: positions start at 1; the first match counts; no match gives `0.0` (a float).
- `evaluate`: an empty question list raises `ValueError`. Build each expected label from `expected_source` and `expected_page`. Call `search_fn` once per question. **Only the top k results count for both scores.** `misses` holds the question items themselves, unchanged and in order.

---

## Running the tests

```bash
pytest tests/test_evaluate.py
```

Right now they fail with `NotImplementedError: TODO: learner implements this`. That's expected. Each test has a comment above it saying what it proves. Run one test at a time with, for example, `pytest tests/test_evaluate.py::test_hit_at_k_at_exactly_k`.

---

## Recommended order

**Python you'll need** (from [PYTHON_BASICS.md](PYTHON_BASICS.md)): [exceptions](PYTHON_BASICS.md#exceptions-raise-try--except) for the `ValueError` rules, [slicing](PYTHON_BASICS.md#slicing-and-rangestart-stop-step) for "the first k items", [`lambda`](PYTHON_BASICS.md#lambda-a-one-line-function-with-no-name) for the small fake `search_fn` functions in the tests, [pytest tools](PYTHON_BASICS.md#pytest-tools-parametrize-fixtures-tmp_path-monkeypatch) for `parametrize` and `tmp_path`, and [how to read a pytest failure](PYTHON_BASICS.md#how-to-read-a-pytest-failure).

1. **Read** the docstrings in `evaluate.py`, and work the four-question example above on paper: get 0.75 and 0.46 yourself.
2. **`hit_at_k`:** the `ValueError` check first, then the yes/no answer. Make the six `test_hit_at_k_...` tests pass. Watch `test_hit_at_k_at_exactly_k` (position k itself counts) and `test_hit_at_k_needs_exact_match`.
3. **`reciprocal_rank`:** make the four `test_reciprocal_rank_...` tests pass. (Hint: `enumerate(..., start=1)` gives positions that start at 1.)
4. **`load_questions`:** read the JSON, then check for empty input and missing keys. Make the six `test_load_questions_...` and `test_example_questions_file_is_valid` tests pass. (Hint: `json.load` and the `in` operator on a dictionary.)
5. **`evaluate`, the worked example:** loop over the questions, build each label, call `search_fn`, and add up both scores. Make `test_evaluate_worked_example` pass. Reuse your `hit_at_k` and `reciprocal_rank`; don't write them again.
6. **`evaluate`, the rules:** only the top k count, the default `k`, one call per question, nothing changed, empty input. Make the other `test_evaluate_...` tests pass, one at a time.
7. **Write your real questions** in `data/eval/questions.json`, from the BCBS 239 text, following the guidelines above. Check that `load_questions` reads them.
8. **Run it for real** once the retriever returns labels (ROADMAP "Keep the source with each chunk"): try two chunk sizes and compare the hit rate and MRR.

Ask for a review after steps 4 and 6.
