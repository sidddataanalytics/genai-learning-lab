# Re-ranking: a second look at what the retriever found

The retriever (see [retrieval.md](retrieval.md)) finds passages by meaning, and it's fast. But its order is rough. **Re-ranking** takes the retriever's short list and looks at it again, more closely: it scores each passage against the question, sorts again, and removes passages that say almost the same thing.

```
question --> retriever.search(k=10) --> 10 candidates --> rerank --> diversify --> first 3 --> answer step
```

Everything for this step is in one file, with no logic yet. Each function only says `raise NotImplementedError`:

- `src/rag_lab/rerank.py`: `overlap_score`, `rerank` and `diversify`.

You write the code. `tests/test_rerank.py` tells you when it's right. The docstrings have worked examples with real numbers: work them out on paper first.

---

## Why the first search can be improved

| | First search (retriever) | Second look (re-rank) |
|---|---|---|
| **Looks at** | every chunk of every document | only the short list, say 10 passages |
| **How** | compares vectors worked out *separately* for the question and each chunk | looks at the question and each passage *together* |
| **So it is** | fast, but its order is rough | slower per passage, but there are only 10 |
| **Decides** | *which* passages are candidates | the *order* of those candidates |

A passage that uses the exact words of the question can sit at position 6, behind passages that are only about the same topic. The second look moves it up.

| Analogy | |
|---|---|
| **AS400** | The first search is a fast `READ` by a keyed access path that gets a few candidate records. The re-rank is a **second sort** on that small result set, by a value you work out for each record, like `ORDER BY` on a computed column. |
| **Alteryx** | After the search, a **Formula** tool works out a new score for each row, and a second **Sort** tool sorts by it. |

**An honest note:** in real projects, the second look is often a *cross-encoder*, a model that reads the question and the passage together. Here it's a simple word-overlap score, so you can check every number by hand and the tests need no model. The *shape* of the step (score the short list, sort again, trim) is the same.

---

## Why near-duplicates waste space

Only a few passages fit in the language model's prompt, and every word costs time and money. Near-duplicates are common here, for two reasons:

- **The chunker's overlap** repeats text between neighbouring chunks, on purpose (see [chunking_embeddings.md](chunking_embeddings.md)).
- **Regulations repeat themselves.** The same wording can appear in the summary and in the main text.

A worked example: 3 passages fit, about 150 words each. If two of them are almost the same, about 150 of the 450 words (one third of the space) add nothing new. Meanwhile, the 4th passage, which might have held the answer, is left out.

| Analogy | |
|---|---|
| **AS400** | `SELECT DISTINCT`, but with tolerance: records that are *almost* equal count as duplicates too. |
| **Alteryx** | The **Unique** tool keeps the first record of each group of duplicates. It drops only *exact* duplicates. `diversify` is a Unique tool that also drops rows that are *similar enough*. |

---

## The three functions

### 1. `overlap_score`: how many words do two texts share?

The **Jaccard similarity** of the two sets of words: the words in *both* texts divided by the words in *either* text.

```
"risk data quality"            -> {risk, data, quality}
"Risk data must be accurate."  -> {risk, data, must, be, accurate}

in both:   {risk, data}                               2
in either: {risk, data, quality, must, be, accurate}  6
score = 2 / 6 = 0.333
```

Words are lower-cased, and punctuation is ignored. Each word counts once. If either text has no words, the score is 0.0.

In Alteryx terms, picture the two word lists as two inputs to a **Join** tool: the J output is "in both", and J + L + R together is "in either".

### 2. `rerank`: sort the candidates by that score

```
query "risk data accuracy"

0  "Governance of the board."     0.0
1  "Risk data accuracy matters."  0.75
2  "Risk reporting."              0.25

rerank  -> [1, 2, 0]        rerank(top_n=2) -> [1, 2]
```

Ties keep the retriever's order, so the retriever's opinion is the tie-breaker. `top_n` must be at least 1, and the list you were given must not be changed.

### 3. `diversify`: drop near-duplicates

Walk the passages in order. Keep one only if its score with **every passage kept so far** is below `max_similarity` (0.8 by default).

```
0  "Banks must report risk data."          keep (first)
1  "Banks must report risk data!"          1.0   with 0 -> drop
2  "Banks must report risk data quickly."  0.833 with 0 -> drop
3  "Boards approve the risk framework."    0.111 with 0 -> keep
```

Run `diversify` **after** `rerank`. Then the passages are best first, so the copy that stays from each group of near-duplicates is the best one.

**Choosing `max_similarity`.** Lower means stricter: more passages count as duplicates. At 1.0, only passages with exactly the same set of words are dropped. Start at 0.8, then look at what gets dropped on BCBS 239.

---

## A little Python you'll need

| Python | What it does |
|---|---|
| `set(...)` | a collection with no repeats. `a & b` gives the items in both sets, `a \| b` the items in either, and `len(...)` counts them. |
| `re.findall(pattern, text)` | every piece of text that matches a pattern, as a list. The hybrid guide ([hybrid.md](hybrid.md)) uses the same word rule. |
| `sorted(items, key=...)` | makes a **new** sorted list and leaves the original alone. When two items have the same key, `sorted` keeps them in their original order. Look up "stable sort". |
| `list.sort()` | sorts the list **in place**, which changes it. That isn't what you want here. |
| `items[:n]` | the first `n` items of a list, or all of them if there are fewer |
| `all(...)` | `True` if every item is true, and `True` for an empty list too. Think about why that helps with the first passage in `diversify`. |
| `x is None` | the right way to check for `None` |

[PYTHON_BASICS.md](PYTHON_BASICS.md) covers several of these in more detail.

---

## Running the tests

```bash
pytest tests/test_rerank.py
```

Right now all 35 fail with `NotImplementedError: TODO: learner implements this`. That's expected. Each test has a comment above it saying what it proves: read those as your requirements. To run one group at a time, use `-k`:

```bash
pytest tests/test_rerank.py -k score
```

---

## An order to implement it

These functions don't need a model, Chroma or the network, so you can do them at any time.

1. **On paper first.** Work through the three docstring examples by hand: write out the word sets and count them. Check your numbers against the comments in `tests/test_rerank.py`.
2. **`overlap_score`, the words.** Write a small helper that turns a text into its set of lower-cased words. If you've done `keyword_score` in `hybrid.py`, it's the same rule, so think about whether to reuse it. Make `test_score_ignores_case_and_punctuation` and `test_score_counts_each_word_once` pass.
3. **`overlap_score`, the number.** Handle "no words" *before* you divide. Then make the worked example, symmetry and float tests pass (`pytest tests/test_rerank.py -k score`).
4. **`rerank`, the checks.** Make `test_rerank_rejects_top_n_below_one` and `test_rerank_empty_list` pass.
5. **`rerank`, the sort.** Make `test_rerank_worked_example` and both tie tests pass. Hint: Python's `sorted` is stable, and stays stable with `reverse=True`, so ties keep their original order as long as the `key` is only the score. Then do `top_n` and `test_rerank_does_not_change_input`.
6. **`diversify`, the checks.** Make `test_diversify_rejects_bad_max_similarity` and `test_diversify_empty_list` pass. Note that 1.0 is allowed but 0 isn't.
7. **`diversify`, the walk.** Keep a list of kept passages. Make the worked example pass, then `test_diversify_drops_score_equal_to_threshold` ("at least" means `>=`), then the two tests about *which* passages you compare against.
8. **Together.** Make `test_rerank_then_diversify` pass. When the whole file is green, ask for a review.
9. **Connect it** (once the retriever works). In a notebook, ask a few questions about BCBS 239 with `search(question, k=10)`, then `rerank(question, ..., top_n=5)` and `diversify(...)`. Compare the top 3 passages with and without the second look. Did the order improve? What did `diversify` drop? Don't wire it into the answer step until you've seen that it helps.
