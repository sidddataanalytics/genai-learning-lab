# Hybrid search: exact words and meaning, together

The retriever finds passages by **meaning**: it compares embeddings (see [retrieval.md](retrieval.md)). That's powerful, but it has a blind spot. **Hybrid search** runs a second, exact-word search alongside it, then merges the two result lists into one.

```
question --> keyword_search ------------> ranking 1  [2, 0, 1]  \
                                                                 --> reciprocal_rank_fusion --> [0, 2, 3, 1]
question --> meaning search (retriever) -> ranking 2  [0, 3, 2]  /
```

Everything for this step is in one file, with no logic yet. Each function only says `raise NotImplementedError`:

- `src/rag_lab/hybrid.py`: `keyword_score`, `keyword_search` and `reciprocal_rank_fusion`.

You write the code. `tests/test_hybrid.py` tells you when it's right. The docstrings have worked examples with real numbers.

---

## Why one search isn't enough

| Search | Good at | Misses |
|---|---|---|
| **Meaning** (embeddings) | Different words, same idea: "combining risk figures" finds "risk data aggregation" | Exact codes and numbers: "BCBS 239", "paragraph 32", an acronym the model never learned. The embedding blurs them into "something about banking rules". |
| **Exact words** (keywords) | Exact codes and numbers, wherever they appear | Synonyms and rewording: "accurate" doesn't match "accuracy"; "combining" doesn't match "aggregation" |

Banking and regulatory documents are full of exactly the things meaning search blurs: document codes (BCBS 239), principle and paragraph numbers, defined terms and acronyms. Someone asking "What does paragraph 32 say?" wants paragraph 32, not a paragraph *about the same topic*.

| Analogy | |
|---|---|
| **AS400** | Exact-word search is SQL `WHERE UPPER(TEXT) LIKE '%BCBS 239%'`: precise, but blind to other wording. Meaning search is a "find similar records" lookup with no exact key. Hybrid search runs both and merges the two lists. |
| **Alteryx** | Two branches from the same input: a **Filter** tool with `Contains()` on one, a **Find Nearest** on the other. A **Union** joins them, a **Summarize** adds up each passage's points, and a **Sort** puts the best first. |

---

## The three functions

### 1. `keyword_score`: how well do the words match?

The share of the query's *distinct* words that appear in the passage: 2 of 3 words found scores 0.667. Words are compared lower-cased, punctuation is ignored, and a word must match a whole word ("risk" isn't found in "risky").

### 2. `keyword_search`: the top k by keyword score

Score every passage, drop the zeros, and return the indexes of the best k, best first. Ties keep the original order. It returns **indexes** (positions in the list), not the passage texts, so its results can be matched with the other search's.

### 3. `reciprocal_rank_fusion`: merge the rankings

Each passage gets `1 / (60 + rank)` points from each list it appears in, with rank 1 at the top. The totals are sorted, highest first. A passage **both** searches found collects points twice, so it rises to the top, even if neither search put it first.

**Why merge ranks, not scores?** The two searches score on different scales. Keyword scores run from 0 to 1 (higher is better); cosine distances run from 0 to 2 (*lower* is better). Adding them makes no sense, and rescaling them needs choices that are easy to get wrong. A rank is always 1, 2, 3 ..., whatever produced it, so ranks merge with no conversion.

In AS400 terms, it's like two departments sending sorted reports, one in amounts and one in percentages. You can't add the columns, but you can award points for each position and add the points, like a league table built from several judges' placings.

---

## A little Python you'll need

| Python | What it does |
|---|---|
| `set(...)` | a collection with no repeats; `a & b` gives the items in both sets |
| `re.findall(pattern, text)` | every piece of text matching a pattern, as a list (see the guardrails guide for patterns) |
| `enumerate(items, start=1)` | each item with its position, counting from 1, which is exactly a rank |
| `sorted(items, key=...)` | sorts using a value you work out for each item. A key that returns a pair, such as (minus the score, the index), sorts by the first value, then breaks ties with the second. |
| a dictionary `{}` | adds up points per passage: look up the index, add to its total |

[PYTHON_BASICS.md](PYTHON_BASICS.md) covers several of these in more detail.

---

## An order to implement it

These functions don't need a model or Chroma, so you can do them at any time. Run one group of tests at a time, for example `pytest tests/test_hybrid.py -k score`.

1. **`keyword_score`.** First, turn a text into its set of lower-cased words, with punctuation dropped. Check that the case, punctuation and whole-word tests pass. Then handle the empty query before you divide, and make sure 0.0 comes back as a float.
2. **`keyword_search`.** Check `k` first. Score every passage, keeping its index with its score. Drop the zeros, sort best first with ties by index, and keep the first k.
3. **`reciprocal_rank_fusion`, the worked example first.** Make `test_fusion_worked_example` pass, and print the totals to compare them with the numbers in its comment.
4. **`reciprocal_rank_fusion`, the edge cases.** Ties go to the smaller index, a repeat counts once, empty input, and a negative `k`. Then check `test_fusion_k_changes_the_result`, and read its comment to see what `k` does.
5. **The two together.** `test_keyword_and_meaning_rankings_fused` uses a hand-written meaning ranking. Read its comment: the passage citing "BCBS 239" moves to the top.
6. **Connect it** (once the retriever works). The retriever's `search` returns passage *texts*, while these functions use *indexes*. Turn each list of texts into indexes, fuse the two rankings, and turn the result back into texts. Then compare answers with and without hybrid search on a few questions that name a paragraph or a code.
