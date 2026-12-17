# Retrieval: storing vectors and searching them by meaning

Chunking and embedding give you one vector per chunk. This step stores those vectors and, when a question comes in, finds the chunks closest to it:

```
prepare once:      chunks ─► embed_texts ─► vectors ─► build_index ─► Chroma collection (data/chroma/)
for each question: question ─► embed_texts ─► one vector ─► search ─► the k closest chunks
```

Both functions are in `src/rag_lab/retriever.py` and contain no logic yet: each one only says `raise NotImplementedError`. You write the code; `tests/test_retriever.py` tells you when it's right.

---

## What a vector store is

| | |
|---|---|
| **Plain meaning** | A database whose main lookup is "which stored rows have vectors nearest to this one?" |
| **AS400 analogy** | A keyed physical file, but the access path works differently. `CHAIN` on a normal logical file finds the record whose key *equals* your value. A vector store's index finds the records whose key is *nearest* your value, so you always get an answer, ranked best first, even when nothing matches exactly. |
| **Alteryx analogy** | A Find Nearest Points tool (the spatial one), except each "point" has 384 coordinates instead of latitude and longitude. |

Each stored item has three parts:

| Part | Example | AS400 analogy |
|---|---|---|
| **id** | `chunk-0` | The relative record number, or a unique key. |
| **document** | the chunk's text | The data fields you want back. |
| **embedding** | 384 numbers | The key field the access path is built over. |

A group of items is a **collection**: think of it as one physical file. `collection_name` lets you keep separate files apart, for example one for BCBS 239 and one for another document.

### Why Chroma

Chroma runs inside your own Python program, like a local library, rather than as a separate server. There's no account and no API key, and it saves its files in `data/chroma/` so you build the index once and search it many times. (`.gitignore` keeps `data/chroma/` out of GitHub, like `data/raw/`.)

---

## What "closest in meaning" means

From the embeddings step: texts with similar meaning get vectors that point in similar directions. So:

1. Embed the question **with the same model** used for the chunks. Vectors from two different models are like keys in two different code pages: comparing them means nothing.
2. Measure the distance from the question's vector to every chunk's vector.
3. Return the chunks with the smallest distance, closest first.

**Cosine distance** compares the *direction* of two vectors and ignores their length. A three-word question and a 500-character chunk on the same topic point the same way, so they count as close. Picture arrows from the centre of a map: cosine asks "how big is the angle between these two arrows?", not "how far apart are their tips?".

The tests use a fake embedding, letter counts of `a`, `b` and `c`, so you can work the answers out by hand:

| Text | Vector | Direction |
|---|---|---|
| `aaaa` | [4, 0, 0] | all "a" |
| `bbbb` | [0, 4, 0] | all "b" |
| `cccc` | [0, 0, 4] | all "c" |
| `aab` (query) | [2, 1, 0] | mostly "a", some "b" |

So for `aab`, the order is `aaaa` (smallest angle), then `bbbb`, then `cccc` (at right angles: nothing in common). That's what `test_results_are_closest_first` checks.

**`k`** is how many chunks to return. Too few and the LLM may miss the answer; too many and you send it noise. 3 to 5 is a common start.

---

## The rules your code must follow

They're in the docstrings and checked by the tests:

**`build_index`**

1. An empty `chunks` list raises `ValueError`.
2. Building again with the same `collection_name` **replaces** the old contents. Think of it like `CLRPFM` before a reload: running the build twice must not store everything twice.
3. Get the vectors through `rag_lab.embedder.embed_texts(chunks, embed_fn=embed_fn)`, then give them to Chroma yourself. If you give Chroma only the text, it quietly embeds it with **its own** default model, which means a download and a different model from yours.
4. Give each item a unique id.
5. Create the collection with cosine distance.

**`search`**

1. An empty or blank `query` raises `ValueError`, before anything else happens.
2. `k < 1` raises `ValueError`.
3. If `k` is larger than the number of chunks, return all of them, closest first, without an error.
4. Searching a collection that was never built raises `LookupError` with a message that mentions `build_index`. Chroma raises its own, less helpful, error; catch it and raise yours. (In RPG terms: check `%FOUND` after the `CHAIN` and show a clear message instead of letting the program halt with a CPF error.)

---

## Why `embed_fn` and `CHROMA_DIR` exist

Same idea as in the embedder: the tests swap in fakes so they run in under a second with no download.

- **`embed_fn`**: the tests pass `letter_counts`. In real use you pass nothing, and `embed_texts` uses `all-MiniLM-L6-v2`. Rule: pass the *same* `embed_fn` to `build_index` and `search`.
- **`CHROMA_DIR`**: a constant at the top of `retriever.py`. A test *fixture* (a setup function that pytest runs before every test) points it at a new temporary folder, so every test starts with an empty store and never touches your real `data/chroma/`. Your code must read `CHROMA_DIR` when the function runs, not copy it somewhere at import time, or the fixture can't redirect it.

---

## Before you start: switch on chromadb

`chromadb` isn't installed yet, so **the tests in `tests/test_retriever.py` are currently *skipped*, not failed.** That's `pytest.importorskip("chromadb")` at the top of the file at work.

**You must uncomment `chromadb` in `requirements.txt` yourself** when you start on `retriever.py`: remove the `#` in front of it, then run:

```bash
pip install -r requirements.txt
```

After that, run the tests:

```bash
pytest tests/test_retriever.py
```

You should see 10 failures, each with `NotImplementedError: TODO: learner implements this`. That's the starting line. Each test has a comment above it saying what it proves; read those as your requirements.

As with `sentence-transformers`, import `chromadb` **inside** each function, not at the top of the file, so the rest of the project still works on a machine without it.

**Dependency:** `build_index` and `search` call `embed_texts` from `src/rag_lab/embedder.py`. The tests only need its fake-`embed_fn` path, so finish steps 1 to 7 of [chunking_embeddings.md](chunking_embeddings.md) first. You don't need the real model for this step.

---

## Recommended order

**Python you'll need** (from [PYTHON_BASICS.md](PYTHON_BASICS.md)): [exceptions](PYTHON_BASICS.md#exceptions-raise-try--except) for catching Chroma's error and raising `LookupError`, [type hints](PYTHON_BASICS.md#type-hints-labels-not-rules) to read the signatures, [pytest tools](PYTHON_BASICS.md#pytest-tools-parametrize-fixtures-tmp_path-monkeypatch) for the `tmp_path` and `monkeypatch` fixture, and [how to read a pytest failure](PYTHON_BASICS.md#how-to-read-a-pytest-failure).

1. **Read** both docstrings in `retriever.py` and the whole of `tests/test_retriever.py`. Work out the expected order for `aab` on paper using the table above.
2. **Explore in a notebook first.** Make a persistent client pointed at a scratch folder, create a collection with cosine distance, `add` three items with ids, documents and embeddings you type by hand, and `query` it. Look at the full result: it's a dictionary of lists of lists. Work out which part holds the texts you need.
3. **The basic `build_index`:** empty-list check, embed, create collection, add. Make `test_build_with_no_chunks_raises_value_error` pass.
4. **Validation in `search`:** make `test_empty_query_raises_value_error` and `test_k_below_one_raises_value_error` pass. They call `build_index` first, which is why it comes before this step.
5. **The basic `search`:** embed the query, query the collection, return the texts. Make `test_finds_closest_chunk` and `test_results_are_closest_first` pass.
6. **The edges:** `test_k_larger_than_chunks_returns_all` (hint: the collection can tell you how many items it holds) and `test_search_before_build_raises_lookup_error`.
7. **Rebuild and separation:** `test_rebuild_replaces_old_chunks` and `test_collections_are_separate`. When the whole file passes, the store behaves like a file you can safely reload.
8. **For real:** in a notebook, chunk `data/processed/bcbs239.txt`, `build_index` it with the real model (no `embed_fn`), and ask a few questions with `search`. Do the top chunks actually answer the question? Try different `k` and chunk sizes.

Ask for a review after steps 7 and 8.
