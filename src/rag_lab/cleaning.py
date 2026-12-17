"""Clean the text the download step wrote, before it is chunked.

    data/processed/<name>.txt
        -> split_pages            one string per page, markers removed
        -> fix_hyphenation        "aggre-\\ngation" -> "aggregation"
        -> collapse_whitespace    tidy spaces and blank lines
        -> strip_repeated_lines   drop running headers and footers
        -> chunk_text ...

Why messy text hurts retrieval:
    Text pulled out of a PDF carries the page layout with it: words
    split at line ends, odd spacing, and the same header or footer on
    every page. Each of these spoils the next steps:
      - a split word "aggre- gation" no longer matches "aggregation",
        either as an exact word or in the embedding;
      - a header such as "Basel Committee on Banking Supervision"
        repeated on every page lands in many chunks, makes them look
        alike, and pushes the useful passage down the results;
      - stray spaces and blank lines waste part of every chunk.

    AS400 analogy: cleansing input records before loading them into a
    production file: trim fields, fix known bad values, and drop the
    report headers that got captured with the data, so the file holds
    only real rows.

    Alteryx analogy: the Data Cleansing tool, plus a Filter that drops
    header rows, placed between the Input tool and everything else.

The page markers:
    rag_lab.download.save_clean_text writes each page as a marker line
    such as "--- page 3 ---" (three dashes, a space, "page", a space,
    the page number, a space, three dashes), followed by that page's
    lines. Pages are separated by one blank line, and the file ends
    with a new line:

        --- page 1 ---
        first line of page 1
        second line of page 1

        --- page 2 ---
        first line of page 2

Each function here does one job and returns new text; none of them
changes what it was given. Look at the real text before deciding which
ones you need (see docs/cleaning.md).
"""


def split_pages(text: str) -> list[str]:
    """Split the downloaded text into pages, without the marker lines.

    Rules:
        - A marker line is a whole line of the form "--- page N ---",
          where N is one or more digits. Spaces at the ends of the line
          are ignored. The same words in the middle of a sentence are
          NOT a marker.
        - Return the text of each page in order: the lines after its
          marker, up to the next marker or the end. Remove whitespace
          (the blank line between pages, the final new line) from the
          start and end of each page's text.
        - A page with no text gives "", and is kept, so that position
          i in the list is always page i + 1.
        - Text before the first marker is ignored if it is only
          whitespace. Otherwise it is kept as a page of its own, at
          the front.
        - Text with no markers at all is one page: [the text, with
          whitespace removed from its start and end].
        - Empty text, or text that is only whitespace, gives [].

    Worked example:
        "--- page 1 ---\\nRisk data\\n\\n--- page 2 ---\\n\\n--- page 3 ---\\nReports\\n"
        -> ["Risk data", "", "Reports"]
        Page 2 had no text, and is still there as "".
    """
    raise NotImplementedError("TODO: learner implements this")


def fix_hyphenation(text: str) -> str:
    """Join words that a PDF split across a line end with a hyphen.

    Typesetting breaks long words at the end of a line: "aggregation"
    is printed as "aggre-" on one line and "gation" on the next. The
    extracted text keeps the break, so neither half matches the word.

    Rules:
        - Join only when ALL of these hold:
            * the hyphen is the last character on its line;
            * the character before the hyphen is a letter;
            * the next line starts straight away (no space) with a
              lowercase letter.
          Then remove the hyphen and the line break, so the two halves
          join: "aggre-\\ngation of data" -> "aggregation of data".
        - If the next line starts with a capital letter, a digit or
          anything else, leave the hyphen and the line break alone:
          "Basel-\\nBased" and "page-\\n2" stay as they are.
        - A hyphen inside a word on one line ("risk-based") is left
          alone.
        - Everything else in the text is unchanged.

    What this can get wrong:
        A real compound word that happens to break at its hyphen,
        "risk-\\nbased", becomes "riskbased". From the text alone it
        can't be told apart from "aggre-\\ngation". That's usually a
        fair price: split words are far more common.
    """
    raise NotImplementedError("TODO: learner implements this")


def collapse_whitespace(text: str) -> str:
    """Tidy spaces, tabs and blank lines.

    Rules, applied in this order:
        1. Every run of spaces and/or tabs becomes ONE space, wherever
           it is in a line.
        2. Spaces at the end of each line are removed. A line of only
           spaces becomes an empty line.
        3. Three or more new lines in a row (that is, two or more blank
           lines) become exactly two (one blank line).
        - Single new lines, and pairs of new lines, stay as they are,
          so lines and paragraphs keep their shape.
        - Nothing else changes.

    Worked example:
        "Risk   data\\t\\tmust be  \\n\\n \\n\\nreported.\\nOn time."
        step 1 -> "Risk data must be \\n\\n \\n\\nreported.\\nOn time."
        step 2 -> "Risk data must be\\n\\n\\n\\nreported.\\nOn time."
        step 3 -> "Risk data must be\\n\\nreported.\\nOn time."

    Not covered: other kinds of space that PDFs sometimes produce, such
    as a non-breaking space or "\\r" from Windows line endings. Look
    for them in the real text before deciding whether they matter.
    """
    raise NotImplementedError("TODO: learner implements this")


def strip_repeated_lines(pages: list[str], min_fraction: float = 0.6) -> list[str]:
    """Remove lines that appear on most pages, such as running headers.

    Arguments:
        pages         the text of each page, e.g. from split_pages.
        min_fraction  a line is removed if it appears on at least this
                      share of the pages. 0.6 means "on 60% of the
                      pages or more".

    Rules:
        - min_fraction must be greater than 0 and at most 1; otherwise
          raise ValueError. Check this first, whatever the pages are.
        - Fewer than 3 pages: return a copy of the list unchanged. With
          so few pages, "repeated" can't be told from "normal".
        - Lines are the parts of a page between "\\n" characters. Two
          lines are "the same" if they are equal after removing spaces
          from their ends.
        - Count, for each line, how many pages it appears on. A line
          appearing twice on one page counts that page once.
        - If that count divided by the number of pages is at least
          min_fraction, remove every copy of that line from every page.
          Empty pages count toward the number of pages.
        - Blank lines are never removed.
        - Keep every other line, unchanged and in its order, and join
          each page's kept lines with "\\n".
        - Return a new list. The input list is not changed.

    Worked example, 4 pages, min_fraction 0.6:
        page 1: "Basel Committee\\nRisk data must be accurate."
        page 2: "Basel Committee\\nReports must be timely.\\nAnnex A"
        page 3: "Basel Committee\\nThe board approves.\\nAnnex A"
        page 4: "Basel Committee\\nSummary."
        "Basel Committee" is on 4 of 4 pages (1.0 >= 0.6): removed.
        "Annex A" is on 2 of 4 pages (0.5 < 0.6): kept.
        -> ["Risk data must be accurate.", "Reports must be timely.\\nAnnex A",
            "The board approves.\\nAnnex A", "Summary."]
        With min_fraction 0.5, "Annex A" would be removed too.

    What this can get wrong:
        - A footer with the page number in it ("Page 3 of 40") is
          different on every page, so it is NOT removed.
        - A real line that genuinely repeats, such as a heading used
          throughout a document, IS removed if it reaches the share.

        AS400 analogy: like spotting the heading lines in a spooled
        report (the same text at the top of every page) and dropping
        them when you copy the report into a database file.
    """
    raise NotImplementedError("TODO: learner implements this")
