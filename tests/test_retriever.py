"""Checks for rag_lab.retriever: build_index and search.

No network and no model download: every test passes a tiny fake
embed_fn, and Chroma writes to a temporary folder that is deleted
afterwards. The whole file is skipped until chromadb is installed.
They fail with NotImplementedError until you write the two functions.
"""

import importlib
import sys

import pytest

pytest.importorskip("chromadb")

from rag_lab import retriever  # noqa: E402  (must come after the skip check)
from rag_lab.retriever import build_index, search  # noqa: E402


def letter_counts(texts):
    """Fake embedding: how many a's, b's and c's each text has."""
    return [[t.count("a"), t.count("b"), t.count("c")] for t in texts]


CHUNKS = ["aaaa", "bbbb", "cccc"]


@pytest.fixture(autouse=True)
def temporary_chroma_dir(tmp_path, monkeypatch):
    """Point Chroma at a fresh empty folder for every test."""
    monkeypatch.setattr(retriever, "CHROMA_DIR", tmp_path / "chroma")


# Proves search returns the chunk whose vector is closest to the query's.
def test_finds_closest_chunk():
    build_index(CHUNKS, embed_fn=letter_counts)
    assert search("aa", k=1, embed_fn=letter_counts) == ["aaaa"]


# Proves results come back closest first: "aab" is nearest "aaaa",
# then "bbbb", and furthest from "cccc".
def test_results_are_closest_first():
    build_index(CHUNKS, embed_fn=letter_counts)
    assert search("aab", k=3, embed_fn=letter_counts) == ["aaaa", "bbbb", "cccc"]


# Proves k larger than the number of chunks returns all of them, no error.
def test_k_larger_than_chunks_returns_all():
    build_index(CHUNKS, embed_fn=letter_counts)
    result = search("aab", k=10, embed_fn=letter_counts)
    assert result == ["aaaa", "bbbb", "cccc"]


# Proves building twice replaces the old index instead of adding duplicates.
def test_rebuild_replaces_old_chunks():
    build_index(CHUNKS, embed_fn=letter_counts)
    build_index(["abab", "cccc"], embed_fn=letter_counts)
    result = search("ab", k=10, embed_fn=letter_counts)
    assert result == ["abab", "cccc"]


# Proves two collection names are kept apart.
def test_collections_are_separate():
    build_index(["aaaa"], embed_fn=letter_counts, collection_name="one")
    build_index(["cccc"], embed_fn=letter_counts, collection_name="two")
    assert search("c", k=5, embed_fn=letter_counts, collection_name="one") == ["aaaa"]


# Proves an empty or blank query is rejected with ValueError.
@pytest.mark.parametrize("query", ["", "   "])
def test_empty_query_raises_value_error(query):
    build_index(CHUNKS, embed_fn=letter_counts)
    with pytest.raises(ValueError):
        search(query, embed_fn=letter_counts)


# Proves k must be at least 1.
def test_k_below_one_raises_value_error():
    build_index(CHUNKS, embed_fn=letter_counts)
    with pytest.raises(ValueError):
        search("aa", k=0, embed_fn=letter_counts)


# Proves searching before building gives a clear LookupError naming build_index.
def test_search_before_build_raises_lookup_error():
    with pytest.raises(LookupError, match="build_index"):
        search("aa", embed_fn=letter_counts, collection_name="never_built")


# Proves building from an empty list is rejected with ValueError.
def test_build_with_no_chunks_raises_value_error():
    with pytest.raises(ValueError):
        build_index([], embed_fn=letter_counts)


# Proves vectors are compared by cosine distance (direction), not by
# straight-line distance: "aaaa" points the same way as "a", but is
# nearer to "aaaab" in a straight line.
def test_uses_cosine_distance():
    build_index(["a", "aaaab"], embed_fn=letter_counts)
    assert search("aaaa", k=1, embed_fn=letter_counts) == ["a"]


# Proves the store is written inside CHROMA_DIR as it is when the
# function runs (the test's temporary folder), not in the project folder.
def test_writes_inside_chroma_dir():
    build_index(CHUNKS, embed_fn=letter_counts)
    assert retriever.CHROMA_DIR.exists()


# Proves the caller's chunks list is left exactly as it was after building.
def test_build_does_not_change_callers_list():
    chunks = ["cccc", "aaaa", "bbbb"]
    build_index(chunks, embed_fn=letter_counts)
    assert chunks == ["cccc", "aaaa", "bbbb"]


# Proves rag_lab.retriever imports when chromadb is missing, i.e. the
# library is imported inside the functions, not at the top. (This one
# already passes; keep it passing when you implement. Like the rest of
# this file, it is skipped until chromadb is installed.)
def test_module_imports_without_chromadb(monkeypatch):
    monkeypatch.setitem(sys.modules, "chromadb", None)
    importlib.reload(retriever)


# Proves the embed_fn you pass is the one used: once with all the chunks
# when building, and once with the query when searching.
def test_uses_given_embed_fn_for_build_and_search():
    calls = []

    def recording_fn(texts):
        calls.append(list(texts))
        return letter_counts(texts)

    build_index(CHUNKS, embed_fn=recording_fn)
    search("aa", k=1, embed_fn=recording_fn)
    assert calls == [CHUNKS, ["aa"]]


# Proves your own vectors are handed to Chroma: building and searching
# still work when Chroma's built-in embedding model is made to fail.
def test_never_uses_chromas_own_model(monkeypatch):
    from chromadb.api.types import DefaultEmbeddingFunction
    from chromadb.utils.embedding_functions.onnx_mini_lm_l6_v2 import ONNXMiniLM_L6_V2

    def must_not_be_called(self, input):
        raise AssertionError("Chroma's own embedding model should not be used")

    monkeypatch.setattr(DefaultEmbeddingFunction, "__call__", must_not_be_called)
    monkeypatch.setattr(ONNXMiniLM_L6_V2, "__call__", must_not_be_called)

    build_index(CHUNKS, embed_fn=letter_counts)
    assert search("aa", k=1, embed_fn=letter_counts) == ["aaaa"]
