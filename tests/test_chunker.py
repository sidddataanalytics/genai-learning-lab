"""Checks for rag_lab.chunker.chunk_text.

They fail with NotImplementedError until you write chunk_text.
"""

import pytest

from rag_lab.chunker import chunk_text


# Proves the basic sliding window: each chunk starts chunk_size - overlap later.
def test_splits_with_overlap():
    assert chunk_text("abcdefghij", 4, 2) == ["abcd", "cdef", "efgh", "ghij"]


# Proves the final chunk may be shorter than chunk_size.
def test_last_chunk_can_be_shorter():
    assert chunk_text("abcdefghi", 4, 2) == ["abcd", "cdef", "efgh", "ghi"]


# Proves overlap 0 gives side-by-side chunks with nothing repeated.
def test_zero_overlap():
    assert chunk_text("abcdef", 3, 0) == ["abc", "def"]


# Proves text shorter than chunk_size comes back as a single chunk.
def test_short_text_is_one_chunk():
    assert chunk_text("abc", 10, 2) == ["abc"]


# Proves text exactly chunk_size long gives one chunk, not a repeat.
def test_text_exactly_chunk_size():
    assert chunk_text("abcd", 4, 2) == ["abcd"]


# Proves empty text gives an empty list.
def test_empty_text_gives_empty_list():
    assert chunk_text("", 4, 2) == []


# Proves all rules hold on real-looking text: no empty chunks, none too
# long, consecutive chunks share `overlap` characters, nothing is lost.
def test_rules_hold_on_longer_text():
    text = "Banks should have strong governance over risk data. " * 20
    size, overlap = 50, 10
    chunks = chunk_text(text, size, overlap)

    assert all(0 < len(c) <= size for c in chunks)
    for before, after in zip(chunks, chunks[1:]):
        assert before[-overlap:] == after[:overlap]
    # Gluing chunks back together (dropping each repeat) rebuilds the text.
    rebuilt = chunks[0] + "".join(c[overlap:] for c in chunks[1:])
    assert rebuilt == text


# Proves a chunk_size of zero or less is rejected.
@pytest.mark.parametrize("bad_size", [0, -5])
def test_rejects_bad_chunk_size(bad_size):
    with pytest.raises(ValueError):
        chunk_text("abcdef", bad_size, 0)


# Proves overlap equal to or bigger than chunk_size is rejected.
@pytest.mark.parametrize("bad_overlap", [4, 5])
def test_rejects_overlap_not_smaller_than_size(bad_overlap):
    with pytest.raises(ValueError):
        chunk_text("abcdefgh", 4, bad_overlap)


# Proves bad settings are rejected even when the text is empty, so the
# settings are checked before the empty-text shortcut.
def test_validates_settings_even_for_empty_text():
    with pytest.raises(ValueError):
        chunk_text("", 0, 0)


# Proves a chunk made only of spaces is kept: spaces are real characters,
# and "no empty chunks" only rules out chunks with zero characters.
def test_keeps_whitespace_only_chunks():
    assert chunk_text("aa    bb", 2, 0) == ["aa", "  ", "  ", "bb"]
