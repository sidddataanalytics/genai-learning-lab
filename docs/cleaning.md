# Cleaning the downloaded text

The download step (`rag_lab.download`) turns each PDF into a text file in `data/processed/`, with a `--- page N ---` line before each page. That text is what gets chunked, embedded and searched, and text pulled out of a PDF is rarely clean. This step adds four small tools to tidy it before chunking.

Everything is in one file, with no logic yet. Each function only says `raise NotImplementedError`:

- `src/rag_lab/cleaning.py`: `split_pages`, `fix_hyphenation`, `collapse_whitespace` and `strip_repeated_lines`.

You write the code. `tests/test_cleaning.py` tells you when it's right. The docstrings have small worked examples.

---

## Why messy text hurts retrieval

| Problem in PDF text | What it spoils |
|---|---|
| A word split at a line end: `aggre-` / `gation` | Neither half matches "aggregation", in keyword search or in the embedding. |
| The same header or footer on every page | It lands in many chunks, makes them look alike, and pushes the useful passage down the results. It also wastes part of every chunk. |
| Runs of spaces, tabs and blank lines | They waste space in every chunk, and the chunk boundaries fall in odd places. |

| Analogy | |
|---|---|
| **AS400** | **Cleansing input records before loading them into a production file**: trim the fields, fix known bad values, and drop the report heading lines that were captured with the data, so the file holds only real rows. A program that loads unchecked spooled-report text into a database gets page headings as rows. |
| **Alteryx** | The **Data Cleansing** tool (remove extra whitespace, tabs and line breaks), plus a **Filter** that drops header rows, placed straight after the Input tool, before anything else. |

### The four tools

| Function | Does | Small example |
|---|---|---|
| `split_pages` | Splits the file on the `--- page N ---` lines, one string per page. Empty pages are kept, so position *i* is page *i* + 1. | `"--- page 1 ---\nA\n\n--- page 2 ---\nB\n"` → `["A", "B"]` |
| `fix_hyphenation` | Joins a word split by a hyphen at a line end, when the next line starts with a lowercase letter. | `"aggre-\ngation"` → `"aggregation"`; `"risk-based"` unchanged |
| `collapse_whitespace` | Turns runs of spaces and tabs into one space, removes trailing spaces, and turns two or more blank lines into one. | `"a  b \n\n\n\nc"` → `"a b\n\nc"` |
| `strip_repeated_lines` | Removes lines found on at least 60% of the pages, such as running headers. | a header on 4 of 4 pages goes; a line on 2 of 4 stays |

Each docstring has a "What this can get wrong" or "Not covered" section. Read it: every cleaning rule removes something, and sometimes that's something you wanted.

---

## Look at the real text first

**Before you decide which of these steps matter, look at the real downloaded text.** Each PDF breaks text differently. One may have hyphenated words on every page, and another none at all. The download step already removes trailing spaces and blank lines inside a page, so `collapse_whitespace` may hardly change anything. Cleaning you don't need only adds risk.

1. Run the download, if you haven't already:

   ```bash
   python -m rag_lab.download
   ```

2. Open `data/processed/bcbs239.txt` in VS Code and read a few pages. Compare them with the same pages in the PDF.

3. Count the lines that end with a hyphen (candidates for `fix_hyphenation`):

   ```bash
   grep -c -- '-$' data/processed/bcbs239.txt
   ```

4. List the lines that repeat most often (candidates for `strip_repeated_lines`). Headers and footers show up near the top of the list:

   ```bash
   sort data/processed/bcbs239.txt | uniq -c | sort -rn | head -20
   ```

5. Write down what you found, and what you expect each step to fix, before you write any code. Afterwards, compare the text before and after cleaning to check that it did what you expected, and nothing more.

Keep this text on your own machine. The BIS terms allow only limited extracts (see `data_sources.json`), so don't commit the text, or notebook outputs that print long parts of it.

---

## An order to implement it

These functions need no model and no Chroma, so you can do them at any time. Run one group of tests at a time, for example `pytest tests/test_cleaning.py -k split`.

1. **`split_pages`.** Every other step works on pages. Start with the download format (`test_split_pages_download_format`), then empty pages, then the edge cases: no markers, text before the first marker, empty text. Hint: the marker must be a *whole line*, so look at the text line by line, or use a pattern with `^` and `$` and the `re.MULTILINE` flag.
2. **`collapse_whitespace`.** Do the three rules in the order the docstring gives, and check the worked example step by step.
3. **`fix_hyphenation`.** Write down the three conditions (the hyphen ends the line, a letter comes before it, a lowercase letter starts the next line), and test each "not joined" case. `str.isalpha()` and `str.islower()` check one character.
4. **`strip_repeated_lines`.** Check `min_fraction` first, then the short list. Count the pages each stripped line appears on (a `set` per page stops a line counting twice), then rebuild each page without the frequent lines. Make sure you build *new* strings in a *new* list.
5. **Connect them** (once you know which ones you need, from the section above). One sensible order for each document:

   ```
   split_pages  ->  collapse_whitespace (each page)  ->  strip_repeated_lines  ->  fix_hyphenation (each page)  ->  chunk_text
   ```

   Tidy lines compare better, so whitespace is collapsed before looking for repeats. Words are joined last, once headers are no longer in the way. Note that a word split across two *pages* isn't joined, because the pages are kept apart. Keeping pages apart lets you record the page number with each chunk later (roadmap step 7, "Keep the source with each chunk").

6. **Check the effect.** Run the same few questions before and after cleaning, using the pipeline or the evaluation step ([evaluate.md](evaluate.md)), and see whether the right passages come back more often.
