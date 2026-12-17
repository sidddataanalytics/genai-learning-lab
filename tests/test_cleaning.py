"""Checks for rag_lab.cleaning: split_pages, fix_hyphenation,
collapse_whitespace and strip_repeated_lines.

No network and no model. The text is short and made up, in the style of
the public BCBS 239 paper, and uses the same "--- page N ---" markers
that rag_lab.download writes.

They fail with NotImplementedError until you write the four functions.
"""

import pytest

from rag_lab.cleaning import (
    collapse_whitespace,
    fix_hyphenation,
    split_pages,
    strip_repeated_lines,
)

# The same layout as rag_lab.download.save_clean_text writes: a marker
# line, the page's lines, a blank line between pages, a new line at the end.
DOWNLOADED = (
    "--- page 1 ---\n"
    "Principles for risk data\n"
    "Banks should govern risk data.\n"
    "\n"
    "--- page 2 ---\n"
    "Risk data should be accurate.\n"
)

# ---------- split_pages ----------


# Proves the download step's format splits into one string per page, in
# order, with the marker lines and the blank line between pages removed.
def test_split_pages_download_format():
    assert split_pages(DOWNLOADED) == [
        "Principles for risk data\nBanks should govern risk data.",
        "Risk data should be accurate.",
    ]


# Proves a page with no text is kept as "", so position i is page i + 1.
def test_split_pages_keeps_empty_page():
    text = "--- page 1 ---\nRisk data\n\n--- page 2 ---\n\n--- page 3 ---\nReports\n"
    assert split_pages(text) == ["Risk data", "", "Reports"]


# Proves page numbers of more than one digit are markers too.
def test_split_pages_two_digit_page_numbers():
    text = "--- page 9 ---\nNine\n\n--- page 10 ---\nTen\n"
    assert split_pages(text) == ["Nine", "Ten"]


# Proves the marker words in the middle of a sentence are not a marker.
def test_split_pages_marker_must_be_whole_line():
    text = "--- page 1 ---\nSee the note --- page 4 --- for details.\n"
    assert split_pages(text) == ["See the note --- page 4 --- for details."]


# Proves text with no markers at all is one page, with outer whitespace removed.
def test_split_pages_no_markers_is_one_page():
    assert split_pages("  Risk data must be accurate.\n") == ["Risk data must be accurate."]


# Proves real text before the first marker is kept as a page of its own,
# at the front, while only whitespace before it is ignored.
def test_split_pages_text_before_first_marker():
    assert split_pages("Title\n--- page 1 ---\nBody\n") == ["Title", "Body"]
    assert split_pages("\n\n--- page 1 ---\nBody\n") == ["Body"]


# Proves empty text, or only whitespace, gives an empty list.
@pytest.mark.parametrize("text", ["", "  \n\n "])
def test_split_pages_empty(text):
    assert split_pages(text) == []


# ---------- fix_hyphenation ----------


# Proves a word split by a hyphen at a line end is joined back together.
def test_hyphen_at_line_end_is_joined():
    assert fix_hyphenation("risk data aggre-\ngation matters") == "risk data aggregation matters"


# Proves several split words in one text are all joined.
def test_several_split_words_joined():
    assert fix_hyphenation("govern-\nance and report-\ning") == "governance and reporting"


# Proves a hyphen inside a word on one line is left alone.
def test_compound_word_on_one_line_is_kept():
    assert fix_hyphenation("a risk-based approach") == "a risk-based approach"


# Proves nothing is joined when the next line starts with a capital, a
# digit or a space.
@pytest.mark.parametrize("text", ["Basel-\nBased", "page-\n2", "data-\n then"])
def test_not_joined_unless_next_line_starts_lowercase(text):
    assert fix_hyphenation(text) == text


# Proves a hyphen that isn't after a letter (a dash or a list mark) is left alone.
@pytest.mark.parametrize("text", ["Totals 2013-\nnext", "Items -\nfirst one"])
def test_not_joined_unless_letter_before_hyphen(text):
    assert fix_hyphenation(text) == text


# Proves text with no hyphens, and empty text, come back unchanged.
@pytest.mark.parametrize("text", ["", "Risk data\nmust be accurate."])
def test_hyphenation_leaves_other_text_unchanged(text):
    assert fix_hyphenation(text) == text


# ---------- collapse_whitespace ----------


# Proves the worked example: runs of spaces and tabs become one space,
# trailing spaces go, and several blank lines become one.
def test_collapse_worked_example():
    text = "Risk   data\t\tmust be  \n\n \n\nreported.\nOn time."
    assert collapse_whitespace(text) == "Risk data must be\n\nreported.\nOn time."


# Proves single new lines and single blank lines are kept as they are.
def test_collapse_keeps_single_newlines_and_one_blank_line():
    text = "Line one\nLine two\n\nNew paragraph"
    assert collapse_whitespace(text) == text


# Proves three new lines (two blank lines) become exactly two.
def test_collapse_three_newlines_become_two():
    assert collapse_whitespace("a\n\n\nb") == "a\n\nb"


# Proves trailing spaces and tabs are removed from every line, not just the last.
def test_collapse_trailing_spaces_on_each_line():
    assert collapse_whitespace("one  \ntwo\t\nthree ") == "one\ntwo\nthree"


# Proves empty text gives empty text.
def test_collapse_empty():
    assert collapse_whitespace("") == ""


# ---------- strip_repeated_lines ----------

def four_pages():
    """A fresh list of four pages for each test, so that a version which
    changes its input can't spoil the next test."""
    return [
        "Basel Committee\nRisk data must be accurate.",
        "Basel Committee\nReports must be timely.\nAnnex A",
        "Basel Committee\nThe board approves.\nAnnex A",
        "Basel Committee\nSummary.",
    ]


# Proves the worked example: a header on 4 of 4 pages is removed, while
# "Annex A" on 2 of 4 pages (0.5, below 0.6) is kept.
def test_strip_removes_header_on_every_page():
    assert strip_repeated_lines(four_pages()) == [
        "Risk data must be accurate.",
        "Reports must be timely.\nAnnex A",
        "The board approves.\nAnnex A",
        "Summary.",
    ]


# Proves the share is "at least": with min_fraction 0.5, a line on
# exactly half the pages is removed too.
def test_strip_threshold_is_inclusive():
    assert strip_repeated_lines(four_pages(), min_fraction=0.5) == [
        "Risk data must be accurate.",
        "Reports must be timely.",
        "The board approves.",
        "Summary.",
    ]


# Proves lines are compared after removing spaces at their ends, and a
# line twice on one page counts that page only once (2 of 3 pages is
# below 0.7, so "Footer" stays).
def test_strip_compares_stripped_lines_and_counts_pages():
    pages = ["  Header \nA\nFooter\nFooter", "Header\nB", "Header  \nC\nFooter"]
    assert strip_repeated_lines(pages, min_fraction=0.7) == [
        "A\nFooter\nFooter",
        "B",
        "C\nFooter",
    ]


# Proves blank lines are never removed, even though they are on every page.
def test_strip_keeps_blank_lines():
    pages = ["Head\nA\n\nB", "Head\nC\n\nD", "Head\nE\n\nF"]
    assert strip_repeated_lines(pages) == ["A\n\nB", "C\n\nD", "E\n\nF"]


# Proves empty pages count toward the number of pages: a line on 2 of 4
# pages (two of them empty) is kept at 0.6.
def test_strip_empty_pages_count():
    pages = ["Head\nA", "Head\nB", "", ""]
    assert strip_repeated_lines(pages) == pages


# Proves fewer than 3 pages come back unchanged, as a new list.
@pytest.mark.parametrize("pages", [[], ["Head\nA"], ["Head\nA", "Head\nB"]])
def test_strip_fewer_than_three_pages_unchanged(pages):
    result = strip_repeated_lines(pages)
    assert result == pages
    assert result is not pages


# Proves the input list is left exactly as it was.
def test_strip_does_not_change_input():
    pages = four_pages()
    strip_repeated_lines(pages)
    assert pages == four_pages()


# Proves min_fraction must be above 0 and at most 1, checked even for
# fewer than 3 pages.
@pytest.mark.parametrize("page_count, bad", [(4, 0), (4, -0.5), (4, 1.5), (0, 0)])
def test_strip_rejects_bad_min_fraction(page_count, bad):
    pages = four_pages()[:page_count]
    with pytest.raises(ValueError):
        strip_repeated_lines(pages, min_fraction=bad)


# Proves min_fraction 1 is allowed: only lines on every page are removed.
def test_strip_min_fraction_one():
    pages = ["Head\nA\nX", "Head\nB\nX", "Head\nC"]
    assert strip_repeated_lines(pages, min_fraction=1) == ["A\nX", "B\nX", "C"]
