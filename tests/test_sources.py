"""Checks for rag_lab.sources: label_chunks, format_citation, citations_for.

No network, no model. The "document" is a tiny fake, and its name,
"example-doc", is fictional.

Most label_chunks tests swap the real chunk_text for a fake (with
monkeypatch), so you can write label_chunks before chunk_text works.
The fake simply cuts a page wherever there is a "|", and records every
call, so each test knows the exact chunks. It is not a real chunker.
One test, marked below, uses the real chunk_text, so it passes only once
chunker.py is written too.

They fail with NotImplementedError until you write the functions.
"""

import pytest

from rag_lab import sources
from rag_lab.sources import citations_for, format_citation, label_chunks

DOC = "example-doc"


@pytest.fixture
def fake_chunker(monkeypatch):
    """Replace chunk_text inside sources.py; return the list of calls made."""
    calls = []

    def fake_chunk_text(text, chunk_size, overlap):
        calls.append((text, chunk_size, overlap))
        return text.split("|")

    monkeypatch.setattr(sources, "chunk_text", fake_chunk_text)
    return calls


def label(text, page, index):
    """A labelled chunk from the fictional document (test helper)."""
    return {"text": text, "source": DOC, "page": page, "chunk_index": index}


# ---------- label_chunks ----------

# Proves each chunk of a one-page document gets the document name,
# page 1, and chunk_index from 0.
def test_label_one_page(fake_chunker):
    assert label_chunks(DOC, ["aaa|bbb"], 10, 2) == [
        label("aaa", 1, 0),
        label("bbb", 1, 1),
    ]


# Proves pages are numbered from 1, and chunk_index carries on across
# pages instead of restarting at 0 on each page.
def test_label_pages_and_running_index(fake_chunker):
    assert label_chunks(DOC, ["aaa|bbb", "ccc", "ddd|eee"], 10, 2) == [
        label("aaa", 1, 0),
        label("bbb", 1, 1),
        label("ccc", 2, 2),
        label("ddd", 3, 3),
        label("eee", 3, 4),
    ]


# Proves blank pages (empty, or only spaces and newlines) are skipped
# without calling chunk_text, but still use up their page number.
def test_label_skips_blank_pages_but_keeps_numbers(fake_chunker):
    result = label_chunks(DOC, ["aaa", "", "  \n ", "bbb"], 10, 2)
    assert result == [label("aaa", 1, 0), label("bbb", 4, 1)]
    assert [text for text, _, _ in fake_chunker] == ["aaa", "bbb"]


# Proves chunk_text is called once per page, with that page alone (so no
# chunk can span two pages) and with chunk_size and overlap unchanged.
def test_label_chunks_each_page_separately(fake_chunker):
    label_chunks(DOC, ["first page", "second page"], 50, 5)
    assert fake_chunker == [("first page", 50, 5), ("second page", 50, 5)]


# Proves an empty or spaces-only document name is refused before any
# chunking happens.
@pytest.mark.parametrize("bad_name", ["", "   "])
def test_label_rejects_empty_doc_name(fake_chunker, bad_name):
    with pytest.raises(ValueError):
        label_chunks(bad_name, ["aaa"], 10, 2)
    assert fake_chunker == []


# Proves a document with no pages gives an empty list.
def test_label_no_pages(fake_chunker):
    assert label_chunks(DOC, [], 10, 2) == []


# Uses the REAL chunk_text: passes only once chunker.py is written too.
# Proves label_chunks works with the real chunker: "abcdef" with size 4
# and overlap 2 gives "abcd" and "cdef" on page 1; page 2 is blank;
# "ghij" is page 3.
def test_label_with_real_chunker():
    assert label_chunks(DOC, ["abcdef", "", "ghij"], 4, 2) == [
        label("abcd", 1, 0),
        label("cdef", 1, 1),
        label("ghij", 3, 2),
    ]


# ---------- format_citation ----------

# Proves the citation layout "<source>, p. <page>".
def test_format_citation():
    assert format_citation(label("Risk data should be accurate.", 7, 12)) == "example-doc, p. 7"


# Proves keys other than source and page are ignored.
def test_format_citation_ignores_other_keys():
    data = {"source": DOC, "page": 2, "note": "extra"}
    assert format_citation(data) == "example-doc, p. 2"


# Proves a missing source or page raises KeyError naming that key.
@pytest.mark.parametrize("missing", ["source", "page"])
def test_format_citation_missing_key(missing):
    data = label("text", 7, 0)
    del data[missing]
    with pytest.raises(KeyError, match=missing):
        format_citation(data)


# ---------- citations_for ----------

LABELLED = [
    label("Risk data should be accurate.", 7, 0),
    label("Reports go to the board.", 9, 1),
    label("Contents", 1, 2),
    label("Contents", 5, 3),
]


# Proves each text gets the citation of its matching chunk, in the order
# the texts were given (not the order of the labelled chunks).
def test_citations_in_order_of_texts():
    texts = ["Reports go to the board.", "Risk data should be accurate."]
    assert citations_for(texts, LABELLED) == ["example-doc, p. 9", "example-doc, p. 7"]


# Proves a text with no matching chunk gives "unknown source", not an error.
def test_citations_unknown_source():
    texts = ["Reports go to the board.", "Something else entirely."]
    assert citations_for(texts, LABELLED) == ["example-doc, p. 9", "unknown source"]


# Proves that when the same text is on two pages, the FIRST chunk's page
# is used.
def test_citations_first_match_wins():
    assert citations_for(["Contents"], LABELLED) == ["example-doc, p. 1"]


# Proves the match must be exact: a different capital letter or an extra
# space is not a match.
def test_citations_exact_match_only():
    texts = ["reports go to the board.", "Reports go to the board. "]
    assert citations_for(texts, LABELLED) == ["unknown source", "unknown source"]


# Proves no texts gives an empty list.
def test_citations_no_texts():
    assert citations_for([], LABELLED) == []
