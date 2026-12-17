# Retrieval: storing chunks and finding the right ones

This step answers one question: **given a user's question, which of my chunks should the LLM read?**
The empty building blocks are in `src/rag_lab/retriever.py` and the checks are in `tests/test_retriever.py`. You write the code.

## Where it sits in the RAG flow

```
prepare once:   chunks ─► embed_fn ─► vectors ─► build_index ─► Chroma collection (on disk)
each question:  query  ─► embed_fn ─► vector  ─► search      ─► top-k chunks ─► (next: the LLM)
```

## The ideas first

### 1. An embedding is a "meaning address"

An embedding model turns a piece of text into a fixed-length list of numbers, a **vector**. Think of it as coordinates on a map of meaning. Texts about similar things land near each other, even when they use different words: "car insurance claim" sits close to "motor policy payout" and far from "chocolate cake recipe".

### 2. "Closest in meaning" is a distance

Because each text is a point, "how similar are these two texts?" becomes "how far apart are these two points?". Chroma measures this with squared Euclidean distance by default: the straight-line distance you learned in school, extended to hundreds of dimensions. Smaller means more similar. **Search = find the k stored points nearest the question's point.**

### 3. A vector store is a database built for that one query

A normal database is very good at `WHERE customer_id = 1042`. It's bad at "give me the 3 rows whose 384 numbers are nearest to these 384 numbers". A **vector store** (here Chroma) keeps each vector next to its original text and is built to answer that nearest-neighbour question fast. Chroma runs locally inside your Python program. There's no server, account or API key, and it saves its files in a folder (`data/processed/chroma`).

| Term | Plain meaning |
|---|---|
| **collection** | A named group of vectors and their texts, like a table. |
| **id** | A unique key for each stored chunk. |
| **document** | The original chunk text, stored so you get words back, not just numbers. |
| **k** | How many nearest chunks to return. |

### Analogies

| Idea | AS400 analogy | Alteryx analogy |
|---|---|---|
| Vector store | A physical file with a special keyed logical file. The key isn't an exact value but "closeness", so a read returns the nearest records, not one exact match. | A data set you've prepared once and saved as a `.yxdb`, so later workflows can read it quickly without redoing the prep. |
| Collection | One physical file (PF) inside a library. | One named output file. |
| `build_index` | A batch job that reads the chunk file, computes a key for each record (the embedding) and writes it to the PF. Run it again and it clears the file first (`CLRPFM`) so you don't get duplicates. | Input Data → a formula that computes each row's vector → Output Data, set to "Overwrite file". |
| `search` | `SETLL` / `READE` on that keyed file, but returning the k nearest records instead of exact key matches. | The Find Nearest tool (spatial): for one point, return the k closest points. Retrieval is the same thing in 384 dimensions instead of 2. |
| `embed_fn` | The routine that builds the key. Writing and reading must build the key the *same way*, or the lookup finds nothing sensible. | Using the same formula in both workflows. |

## How the tests avoid the internet and a model download

A real embedding model is a large download and is slow to load. To check your *logic*, the tests don't need real meaning. They use `letter_counts`, a fake `embed_fn` that turns each text into 26 numbers: how many a's, b's, … z's it contains. So "zigzag zebra" is "closest" to "zebras zigzag" because they share letters. That's a silly kind of meaning, but the right answer is known in advance, which is exactly what a test needs.

Each test also gets its own empty temporary folder for Chroma, by swapping `retriever.CHROMA_PATH` for pytest's `tmp_path`. It's like pointing a program at a scratch test library instead of production.

**Why `LookupError` and not `RuntimeError` for "not built yet"?** Python's `NotImplementedError` is a kind of `RuntimeError`. If the rule used `RuntimeError`, that test would pass today without you writing anything. Picking an error type the placeholder can't accidentally satisfy keeps the test honest.

## Before you start: switch on chromadb

**You must uncomment `chromadb` in `requirements.txt` yourself** when you start `retriever.py` (this change deliberately doesn't touch that file). Then install it:

```bash
pip install -r requirements.txt
```

Until chromadb is installed, `tests/test_retriever.py` shows as **skipped**, not failed. That's `pytest.importorskip("chromadb")` at work. Once it's installed, the tests will **fail** with `NotImplementedError` until you fill in the functions. That's expected, and it's your to-do list.

Run just these tests with:

```bash
pytest tests/test_retriever.py -v
```

## A note on the default embedder

When `embed_fn` is `None`, the functions should use the embedder in `src/rag_lab/embedder.py`. **That file doesn't exist in the repository yet.** It belongs to the embedding step (and `sentence-transformers` in `requirements.txt`). The tests always pass their own `embed_fn`, so you can finish and test the retriever without it. Wire up the `None` case once `embedder.py` exists, and import it inside the function too, so the module still loads without it.

## Recommended order to implement

Work one test at a time. After each step, run the tests and watch one more turn green.

1. **Read the docstrings** in `retriever.py`. They are the specification.
2. **Empty query check** in `search`: the smallest piece, with no Chroma needed. Test: `test_empty_query_raises_value_error`.
3. **`build_index`, basic version:** make a client that saves to `CHROMA_PATH`, create the collection, and add ids, documents and the vectors from `embed_fn`. Nothing passes yet. Build it and move on.
4. **`search`, basic version:** embed the query, ask the collection for the nearest results, and return the texts. Tests: `test_search_returns_closest_chunk_first`, `test_search_returns_k_strings`, `test_uses_the_given_embed_fn`, `test_collections_are_separate`.
5. **k larger than the number of chunks:** find out what Chroma does when you ask for too many results, then make it return all of them quietly. Test: `test_k_larger_than_chunks_returns_all`.
6. **Search before build:** find out what Chroma does when a collection doesn't exist, and turn that into a `LookupError` that mentions `build_index`. Test: `test_search_before_build_raises_clear_error`.
7. **Re-running `build_index`:** make sure a second run replaces the collection and doesn't add duplicates. Test: `test_rebuilding_does_not_duplicate`.
8. **The `embed_fn=None` default**, once `embedder.py` exists.

Hints, not answers:

- Look in the Chroma documentation for a *persistent* client, and for how to add items when **you** supply the embeddings.
- When you supply your own vectors, tell Chroma not to use its built-in embedding function. Otherwise it may try to download a model.
- The query result is nested (one list per query), so look carefully at its shape before returning.

When you have an attempt, ask for a review and I'll comment with hints rather than rewriting it.
