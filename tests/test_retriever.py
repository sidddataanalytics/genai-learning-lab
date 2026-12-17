"""Checks for rag_lab.retriever. No internet and no model download.

Instead of a real embedding model, the tests use `letter_counts`: each text
becomes 26 numbers, how many a's, b's, ... z's it has. It's a silly notion of
"meaning", but it's fast, predictable and lets us know the right answer in
advance. Each test gets its own temporary Chroma folder via `tmp_path`.

These tests are SKIPPED until chromadb is installed, and then FAIL with
NotImplementedError until you write retriever.py.
"""

import pytest

pytest.importorskip("chromadb")

from rag_lab import retriever

CHUNKS = ["the cat sat", "a dog barked", "zebras zigzag"]


def letter_counts(texts):
    """Fake embed_fn: turn each text into 26 letter counts (a to z)."""
    alphabet = "abcdefghijklmnopqrstuvwxyz"
    return [[float(t.lower().count(ch)) for ch in alphabet] for t in texts]


@pytest.fixture(autouse=True)
def temp_chroma(tmp_path, monkeypatch):
    """Point the retriever at an empty temporary folder for each test."""
    monkeypatch.setattr(retriever, "CHROMA_PATH", tmp_path / "chroma")


# Proves the nearest chunk comes first: "zigzag zebra" shares its letters with "zebras zigzag".
def test_search_returns_closest_chunk_first():
    retriever.build_index(CHUNKS, embed_fn=letter_counts)
    results = retriever.search("zigzag zebra", k=1, embed_fn=letter_counts)
    assert results == ["zebras zigzag"]


# Proves search gives back plain text (not ids or numbers) and exactly k items.
def test_search_returns_k_strings():
    retriever.build_index(CHUNKS, embed_fn=letter_counts)
    results = retriever.search("cat", k=2, embed_fn=letter_counts)
    assert len(results) == 2
    assert all(isinstance(r, str) for r in results)
    assert all(r in CHUNKS for r in results)


# Proves asking for more chunks than exist returns all of them, without an error.
def test_k_larger_than_chunks_returns_all():
    retriever.build_index(CHUNKS, embed_fn=letter_counts)
    results = retriever.search("cat", k=10, embed_fn=letter_counts)
    assert sorted(results) == sorted(CHUNKS)


# Proves an empty or blank query is rejected with ValueError.
@pytest.mark.parametrize("bad_query", ["", "   "])
def test_empty_query_raises_value_error(bad_query):
    retriever.build_index(CHUNKS, embed_fn=letter_counts)
    with pytest.raises(ValueError):
        retriever.search(bad_query, embed_fn=letter_counts)


# Proves searching before build_index gives a clear LookupError that says what to do.
def test_search_before_build_raises_clear_error():
    with pytest.raises(LookupError, match="build_index"):
        retriever.search("cat", embed_fn=letter_counts)


# Proves the embed_fn you pass in is the one actually used, for both building and searching.
def test_uses_the_given_embed_fn():
    calls = []

    def recording_embed(texts):
        calls.append(list(texts))
        return letter_counts(texts)

    retriever.build_index(CHUNKS, embed_fn=recording_embed)
    retriever.search("cat", embed_fn=recording_embed)
    assert calls[0] == CHUNKS
    assert calls[1] == ["cat"]


# Proves building twice replaces the collection instead of adding duplicates.
def test_rebuilding_does_not_duplicate():
    retriever.build_index(CHUNKS, embed_fn=letter_counts)
    retriever.build_index(CHUNKS, embed_fn=letter_counts)
    results = retriever.search("cat", k=10, embed_fn=letter_counts)
    assert len(results) == len(CHUNKS)


# Proves different collection names keep their chunks apart.
def test_collections_are_separate():
    retriever.build_index(["apple pie"], embed_fn=letter_counts, collection_name="fruit")
    retriever.build_index(["engine oil"], embed_fn=letter_counts, collection_name="cars")
    results = retriever.search("apple", k=10, embed_fn=letter_counts, collection_name="fruit")
    assert results == ["apple pie"]
