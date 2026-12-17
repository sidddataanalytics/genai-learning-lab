# Sources: keeping the document and page with every chunk

`chunk_text` cuts a document into pieces. Once a piece is in the vector store, it's just text: nothing says which document it came from, or which page. Then an answer can't point to its source, and nobody can check it.

This step carries the **document name** and **page number** with every chunk, from the moment it's cut, so the final answer can say "example-doc, p. 7".

Everything is in one file, with no logic yet. Each function only says `raise NotImplementedError`:

- `src/rag_lab/sources.py`: `label_chunks`, `format_citation` and `citations_for`.

You write the code. `tests/test_sources.py` tells you when it's right. Nothing here needs the internet, a model or an API key. The document name in the examples, `example-doc`, is fictional.

---

## The idea

| | |
|---|---|
| **Plain meaning** | Each chunk becomes a small record: its text, plus the document name, page number and a running number. The labels travel with the text through search, so every retrieved passage can be traced back. |
| **AS400 analogy** | **A key carried alongside a record.** When you copy records into a work file, you keep the original file name and relative record number (RRN) in each record, so any result can be `CHAIN`ed back to where it came from. Here the key is document + page. |
| **Alteryx analogy** | Ticking *"Output File Name as Field"* on the Input Data tool, and adding a RecordID, so every row still says which file and row it came from at the end of the workflow. |

```
pages of one document  ->  label_chunks     ->  labelled chunks
one labelled chunk     ->  format_citation  ->  "example-doc, p. 7"
retrieved texts        ->  citations_for    ->  one citation per text
```

A labelled chunk:

```python
{"text": "Risk data should be accurate.", "source": "example-doc",
 "page": 7, "chunk_index": 12}
```

### Why every answer must point to its source page

- **Anyone can check it.** A reader opens page 7 and confirms the answer says what the document says. A model can misread a passage, or state something it doesn't contain. The page number is how you catch that.
- **Regulated work expects it.** A statement about a requirement is expected to name the clause and page it comes from. That's data lineage, which is what BCBS 239 itself asks banks for.
- **It shows where retrieval goes wrong.** If answers keep citing the wrong page, the fault is in chunking or search, not the model.

---

## The rules, with a worked example

### `label_chunks`

Suppose a three-page fictional document, where page 2 is blank, and a chunker that cuts page 1 into two chunks:

| Page | Text | Chunks | Labels |
|---|---|---|---|
| 1 | `"aaa\|bbb"` | `aaa`, `bbb` | page 1, chunk_index 0 and 1 |
| 2 | `""` (blank) | skipped | page number 2 is used up |
| 3 | `"ccc"` | `ccc` | page **3** (not 2), chunk_index **2** |

The three rules that matter:

1. **One page at a time.** Call `chunk_text` on each page separately, never on the pages joined together. Then a chunk can never start on one page and end on the next, so every chunk has exactly one page number.
2. **Blank pages are skipped but still counted.** A blank page (empty, or only spaces and newlines) gives no chunks, but the next page is still page 3. Otherwise every citation after a blank page would point one page too early, and you'd never notice.
3. **`chunk_index` runs across the whole document.** It doesn't restart at 0 on each page. Like a sequence number in a work file, it's unique within the document.

An empty `doc_name` raises `ValueError`: a chunk with no source can't be cited.

### `format_citation`

`{"source": "example-doc", "page": 7, ...}` → `"example-doc, p. 7"`. A missing `source` or `page` raises `KeyError`. That's what `label["page"]` already does, so no extra check is needed.

### `citations_for`

Search returns only the passage texts. `citations_for` looks each one up among the labelled chunks and returns its citation:

| Retrieved text | Matching labelled chunk | Citation |
|---|---|---|
| `"Reports go to the board."` | page 9 | `example-doc, p. 9` |
| `"Something else."` | none | `unknown source` |
| `"Contents"` | pages 1 **and** 5 | `example-doc, p. 1` (the first) |

- The match must be **exact**: same characters, spaces and capitals.
- No match gives `"unknown source"`, not an error and not a guess. Saying "I don't know where this came from" is honest. A guessed page is worse than none.
- The texts keep their order: search returns best first, and so do the citations.

---

## How the tests work without a chunker

`chunk_text` in `chunker.py` may still be a stub when you start this step. So most `label_chunks` tests use a **fake chunker**: pytest's `monkeypatch` swaps it in for the duration of one test. The fake simply cuts a page wherever there's a `|` (`"aaa|bbb"` → `["aaa", "bbb"]`). It also records every call, so a test can check that each page was chunked on its own, with `chunk_size` and `overlap` passed through unchanged. It isn't a real chunker, and it doesn't solve that exercise.

For the swap to work, **call `chunk_text` exactly as it's imported at the top of `sources.py`**:

```python
from rag_lab.chunker import chunk_text   # already at the top of sources.py
```

Don't import it again inside your function. The test replaces the name `chunk_text` inside `sources.py`, so a second import inside the function would fetch the real one again. Then the fake tests would fail with the chunker's `NotImplementedError`. ([PYTHON_BASICS.md](PYTHON_BASICS.md) explains `monkeypatch`.)

One test, `test_label_with_real_chunker`, uses the real `chunk_text`. It passes only once `chunker.py` is written too. That's expected: leave it until last.

---

## Running the tests

```bash
pytest tests/test_sources.py
```

Right now all 17 tests fail with `NotImplementedError: TODO: learner implements this`. That's expected. Each test has a comment above it saying what it proves: read those as your requirements.

---

## Recommended order

1. **Read** the module docstring and the three function docstrings in `sources.py`. On paper, label the three-page example above, then add a blank page at the start and redo it.
2. **`format_citation`:** the simplest. Make the three `test_format_citation...` tests pass.
3. **`citations_for`:** loop over the texts and, for each, over the labelled chunks. Stop at the first match (hint: `break`, or a small helper that `return`s). Make the five `test_citations_...` tests pass.
4. **`label_chunks`, one page:** check `doc_name`, then call `chunk_text` on the page and build the dictionaries. Make `test_label_one_page`, `test_label_rejects_empty_doc_name` and `test_label_no_pages` pass.
5. **`label_chunks`, many pages:** page numbers from 1, and a `chunk_index` counter that does **not** restart per page. Make `test_label_pages_and_running_index` and `test_label_chunks_each_page_separately` pass. (Hint: `enumerate(pages, start=1)`.)
6. **`label_chunks`, blank pages:** skip them without calling `chunk_text`, but keep their page numbers. Make `test_label_skips_blank_pages_but_keeps_numbers` pass. (Hint: `.strip()`. If you used `enumerate`, the numbering is already right.)
7. **With the real chunker:** once `chunker.py` passes its own tests, `test_label_with_real_chunker` should pass with no change to `sources.py`.
8. **Try it in a notebook** on the real BCBS 239 text: read `data/processed/bcbs239.txt`, split it into pages on the `--- page N ---` markers, and run `label_chunks("bcbs239", pages, 500, 50)`. Check a few labels against the PDF.

Ask for a review after steps 3 and 6.

---

## Later: storing the labels

So far the labels live in a Python list. The next step is to store each chunk's `source`, `page` and `chunk_index` in the vector store alongside its text and embedding (Chroma calls this **metadata**). Then search can return them directly, and `citations_for` becomes a fallback rather than the main route. The answer step ([answer.md](answer.md)) can then show "example-doc, p. 7" beside each numbered passage.
