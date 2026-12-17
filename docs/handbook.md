# The fictional handbook: a practice corpus with checked questions

`examples/handbook/` holds a small, **entirely fictional** document, the *Example Data Governance Handbook* of a made-up company, plus 20 questions with known answers. It exists so you can build and test the RAG pipeline without depending on a licensed source.

Nothing in it describes a real organisation, person or policy. The first line of every page says so.

| File | What it is |
|---|---|
| `page_01.txt` … `page_10.txt` | Ten pages of plain text, 150–250 words each, one topic per page. |
| `questions.json` | 20 questions, two per page, each with its page and an exact phrase from that page. |
| `tests/test_handbook_corpus.py` | Checks that the files still do their job (see "Adding your own pages"). These tests already pass. |

The pages:

| Page | Topic | Page | Topic |
|---|---|---|---|
| 1 | Purpose and data ownership | 6 | Quality thresholds |
| 2 | The data dictionary | 7 | Reporting data incidents |
| 3 | Naming standards | 8 | How long data is kept |
| 4 | Access reviews | 9 | Late or missing data |
| 5 | Sign-off for new reports | 10 | Escalation |

Each page has specific, checkable facts, such as numbers, roles and time periods, and each `expected_phrase` appears on **one page only**. The tests check that.

The three placeholder questions in `data/eval/questions_example.json` already use the name `example-handbook`, and ask about the data dictionary (page 2), report sign-off (page 5) and late figures (page 9). This handbook puts those topics on those pages, so the placeholders now have real answers too.

---

## What it's for

| | |
|---|---|
| **Plain meaning** | A small test document whose right answers are known in advance. You can run every step on it (chunk, label, embed, search, evaluate, answer) and check the results by hand. |
| **AS400 analogy** | A test library with a few hand-made records, so you know what every program should output before you run it against production data. |
| **Alteryx analogy** | A Text Input tool with a handful of rows you typed yourself, used to build and check a workflow before you point it at the live source. |

Use it to:

- **Develop the pipeline end to end** with no licence limits. You can commit it, paste it into notebooks, quote it in an issue, or share it. It's all invented.
- **Exercise the evaluation step** (`src/rag_lab/evaluate.py`): 20 questions with known pages.
- **Compare search methods** (`src/rag_lab/hybrid.py`). The `note` field marks two kinds of question:
  - **meaning-based** (4 questions): worded with few words from the page, such as "powerful admin-style permissions" for *privileged access*. Embedding search should do better on these.
  - **keyword** (4 questions): contain an exact term or number, such as `RS-1`, `rpt_`, `97%` or `PROVISIONAL`. Keyword search should do better on these.

  Score each group separately, and you can see what hybrid search adds.
- **Check answers by hand.** `expected_phrase` is the exact text the answer should rest on, so you can see at a glance whether the answer step quoted the right page.

---

## What it can NOT tell you

**A fictional document is much easier than a real one.** Good scores here don't mean good scores on BCBS 239. Treat this corpus as a smoke test: if the pipeline fails here, it's broken; if it passes here, it might work on real documents.

| Here | In a real document |
|---|---|
| Clean plain text, written for the purpose. | Text pulled out of a PDF: broken lines, headers and footers on every page, hyphenated words, page numbers mixed into sentences. |
| One topic per page, and each fact on one page only. | Topics spread over several pages, the same fact repeated in a summary and a detail section, cross-references. |
| No tables, footnotes or lists of numbered principles. | All of those, which chunk badly. |
| Short pages: each is only one or two chunks. | Long pages, where the right chunk competes with others from the same page. |
| The questions were written by the same author as the pages, so they share vocabulary, even the "meaning-based" ones. | Real users phrase things in ways nobody predicted. |
| 10 pages: with `k = 3`, even a **random** guess finds the right page about 30% of the time. | Dozens of pages, so chance hits are rare. |

So: develop and debug here, then measure on the real document with your own questions, as [evaluate.md](evaluate.md) describes.

---

## Using the questions with the evaluation stubs

`evaluate.py`'s functions are stubs you write yourself (see [evaluate.md](evaluate.md)). Once they work:

1. **Load the questions.** `load_questions("examples/handbook/questions.json")`. The file has the three keys `load_questions` needs (`question`, `expected_source`, `expected_page`). `expected_phrase` and `note` are extra keys, which `load_questions` keeps.

2. **Know what a right answer looks like.** `evaluate` builds the expected label from two fields: `expected_source` `"example-handbook"` and `expected_page` `7` give `"example-handbook p.7"`. So your `search_fn` must return labels in that form, best first.

3. **Load the pages** as a list of strings, one per page, in page order. Reading files is plain Python, not part of any exercise:

   ```python
   from pathlib import Path

   files = sorted(Path("examples/handbook").glob("page_*.txt"))
   pages = [f.read_text(encoding="utf-8") for f in files]   # pages[0] is page 1
   ```

   `sorted` puts them in the right order because the names are zero-padded (`page_02` comes before `page_10`).

4. **Chunk and label them** with the source-labelling step (`label_chunks` in `src/rag_lab/sources.py`, added in a separate pull request), using `"example-handbook"` as the document name. Every chunk then carries its page.

5. **Write a small `search_fn`** that runs your search on a question and turns each result into its label (`"example-handbook p.<page>"`). Pass it to `evaluate(questions, search_fn, k=3)`.

6. **Read the misses.** `evaluate` returns the questions it missed. For each one, open the expected page, find `expected_phrase`, and ask why search didn't find it: was the wording too different, or did a page with similar words win?

Before your search works, you can try `evaluate` with a fake `search_fn` that always returns the same labels, for example `lambda q: ["example-handbook p.1", "example-handbook p.2"]`. That should score a hit only for the four questions about pages 1 and 2: a quick check that your scoring is right.

---

## Adding your own pages

1. **Add the file** as the next number, zero-padded: `page_11.txt`.
2. **Start it with the fictional line**, the same first line as the other pages, so nobody mistakes it for a real policy.
3. **Keep it between 150 and 250 words**, about one topic of the same made-up company. Don't copy or paraphrase a real document, and don't use real organisations or people.
4. **Give it facts that appear on that page only.** Before you use a number or role, search the other pages for it.
5. **Add one or two questions** to `questions.json`, in your own everyday words, each with `expected_page` and a short `expected_phrase` copied exactly from the page. Don't put the phrase itself in the question.
6. **Update the test's counts.** `tests/test_handbook_corpus.py` expects exactly 10 pages and 20 questions. Change `PAGE_NUMBERS = range(1, 11)` and the `20` in `test_questions_have_four_keys` to match.
7. **Run the tests**, and fix anything they report:

   ```bash
   pytest tests/test_handbook_corpus.py
   ```

   The most common failure is `test_phrase_is_on_no_other_page`: your phrase also appears on another page, so the question no longer has one right answer. Choose a longer or more specific phrase.
