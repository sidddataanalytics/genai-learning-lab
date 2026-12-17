# Chunking and embeddings: the next two steps

The download step (see [LEARNING.md](../LEARNING.md)) gives you clean text in `data/processed/`. The next two steps get that text ready to be searched:

```
data/processed/*.txt ─► chunk_text ─► chunks ─► embed_texts ─► one vector per chunk ─► (later: store and search)
```

Both functions exist in `src/rag_lab/` but contain no logic yet. Each one only says `raise NotImplementedError`. You write the code; the tests in `tests/` tell you when it's right.

---

## Chunking: `src/rag_lab/chunker.py`

| | |
|---|---|
| **Plain meaning** | Cut one long document into short, slightly overlapping pieces of text. |
| **AS400 analogy** | Reading a long source member in fixed-length records, but where each record also repeats the last few characters of the one before, so nothing on a record boundary is lost. |
| **Alteryx analogy** | A Text to Columns / Tokenize step that splits one huge field into many rows, one row per piece. |

### Why split at all?

- **An LLM can only take so much text at once.** You can't send all 28 pages of BCBS 239 with every question, and even when you could, it's slow and costly.
- **Search works better on small pieces.** One embedding for a whole document is an average of every topic in it. A chunk about "Principle 6: adaptability" has a clear meaning, so a question about adaptability finds it.
- **The LLM gets only what's relevant.** You send the 3 or 4 best chunks, not the whole document.

### The two settings

| Setting | Meaning | Analogy |
|---|---|---|
| `chunk_size` | The most characters one chunk may hold. | The record length of a physical file. |
| `overlap` | How many characters each chunk repeats from the end of the one before. | Like a print report repeating the last line of the previous page at the top of the next. |

Example with `chunk_size=4`, `overlap=2`:

```
text:    a b c d e f g h i j
chunk 1: a b c d
chunk 2:     c d e f
chunk 3:         e f g h
chunk 4:             g h i j
```

Each chunk starts `chunk_size - overlap` = 2 characters after the last one. Without overlap, a sentence that falls across a boundary is cut in two, and neither half makes sense alone.

**The trade-off.** Bigger chunks keep more context but make the search less precise. More overlap protects boundaries but stores more repeated text. There's no single right value: later you'll try a few and compare. Here the size is counted in characters, to keep it simple. Real projects often count words or *tokens* (the pieces an LLM reads text in) instead.

### The rules your code must follow

These are in the docstring and checked by `tests/test_chunker.py`:

1. No chunk is empty.
2. Each chunk after the first starts with the last `overlap` characters of the chunk before it.
3. The final chunk may be shorter than `chunk_size`.
4. Stop once a chunk reaches the end of the text, so the last chunk always adds new text.
5. Empty text gives an empty list.
6. `chunk_size <= 0`, or `overlap >= chunk_size`, raises `ValueError`. Think about why: what would happen to the starting position if the step were zero or negative?

---

## Embeddings: `src/rag_lab/embedder.py`

| | |
|---|---|
| **Plain meaning** | Turn each chunk into a list of numbers that stands for its *meaning*. |
| **AS400 analogy** | Like building a key field for each record. Here, though, the key captures meaning, and records with *similar* meaning get *nearby* keys, not just equal ones. |
| **Alteryx analogy** | A Formula tool that adds 384 new numeric columns to each row, calculated by a trained model instead of a formula you wrote. |

### What an embedding is

An **embedding** is a list of numbers, also called a **vector**. The model `all-MiniLM-L6-v2` gives 384 numbers per text. You can't read meaning from any single number. What matters is that the model was trained so that:

- "risk data aggregation" and "combining risk figures" get vectors that are **close together**;
- "risk data aggregation" and "holiday rota" get vectors that are **far apart**.

To answer a question later, you embed the question the same way, then look for the chunk vectors closest to it. That's the "find the relevant passages" half of RAG.

Think of a map: every chunk becomes a point, and chunks about the same topic sit near each other. A question becomes a point too, and you pick its nearest neighbours.

### Why `embed_fn` is a parameter

`embed_texts(texts, embed_fn=None)` lets the caller pass in the function that does the embedding:

- **In tests**, a tiny fake is passed in. It just counts letters, so tests run in a split second with no download.
- **In real use**, you pass nothing, and the function loads `all-MiniLM-L6-v2` (about 90 MB, downloaded once on first use).

In AS400 terms, it's like a program that takes the name of the program to call as a parameter: production passes the real one, and a test passes a stub.

### Why the import goes inside the function

`sentence-transformers` is large and isn't installed yet. If `embedder.py` imported it at the top, then *any* code that imports `rag_lab.embedder`, including the tests, would crash. Importing it inside the function means it's only needed when you actually use the real model. One test, `test_module_imports_without_sentence_transformers`, checks this, and it already passes. Keep it passing.

**You must switch on `sentence-transformers` yourself** when you reach this step: remove the `#` in front of it in `requirements.txt`, then run `pip install -r requirements.txt`. It also installs PyTorch, which is a large download.

---

## Running the tests

Run only the tests for the file you're working on:

```bash
pytest tests/test_chunker.py
```

```bash
pytest tests/test_embedder.py
```

Right now they fail with `NotImplementedError: TODO: learner implements this`. That's expected: it means "this hasn't been written yet". Each test has a comment above it saying what it proves. Read those comments as your requirements. Your goal is to turn each failure into a pass, one at a time.

---

## Recommended order

**Python you'll need** (from [PYTHON_BASICS.md](PYTHON_BASICS.md)): [slicing and `range`](PYTHON_BASICS.md#slicing-and-rangestart-stop-step) for the chunk loop, [exceptions](PYTHON_BASICS.md#exceptions-raise-try--except) for the `ValueError` checks, [type hints](PYTHON_BASICS.md#type-hints-labels-not-rules) to read the signatures, [pytest tools](PYTHON_BASICS.md#pytest-tools-parametrize-fixtures-tmp_path-monkeypatch) for `parametrize` and `monkeypatch` in the tests, and [how to read a pytest failure](PYTHON_BASICS.md#how-to-read-a-pytest-failure).

1. **Read** `chunker.py`'s docstring and `tests/test_chunker.py`. Work through the `abcdefghij` example on paper first.
2. **Validation first:** write the `ValueError` checks. Make the two `test_rejects_...` tests pass.
3. **Empty text:** make `test_empty_text_gives_empty_list` pass.
4. **The main loop:** make `test_splits_with_overlap`, `test_zero_overlap` and `test_short_text_is_one_chunk` pass.
5. **The edges:** make `test_last_chunk_can_be_shorter` and `test_text_exactly_chunk_size` pass. These catch the classic "one chunk too many" mistake.
6. **The full check:** `test_rules_hold_on_longer_text`. When the whole of `test_chunker.py` passes, try `chunk_text` in a notebook on `data/processed/bcbs239.txt`.
7. **Embedder with the fake:** make `test_empty_list_does_not_call_embed_fn`, then `test_one_vector_per_text_in_order`, `test_calls_embed_fn_once_with_all_texts` and `test_returns_lists_of_floats` pass. You don't need `sentence-transformers` for these.
8. **The real model last:** uncomment `sentence-transformers` in `requirements.txt`, install it, write the `embed_fn is None` branch, and try it in a notebook on a few chunks of BCBS 239.

Ask for a review after steps 6 and 8.
