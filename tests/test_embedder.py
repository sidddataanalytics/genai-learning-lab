"""Checks for rag_lab.embedder.embed_texts.

No model is downloaded: every test passes a tiny fake embed_fn.
They fail with NotImplementedError until you write embed_texts.
"""

import importlib
import sys

from rag_lab import embedder
from rag_lab.embedder import embed_texts


def letter_counts(texts):
    """Fake embedding: how many a's, b's and c's each text has."""
    return [[t.count("a"), t.count("b"), t.count("c")] for t in texts]


# Proves embed_fn is used and gives one vector per text, in the same order.
def test_one_vector_per_text_in_order():
    result = embed_texts(["aab", "ccc", "abc"], embed_fn=letter_counts)
    assert result == [[2.0, 1.0, 0.0], [0.0, 0.0, 3.0], [1.0, 1.0, 1.0]]


# Proves the result is plain lists of floats, even when embed_fn returns
# ints inside tuples (the real model returns a numpy array instead).
def test_returns_lists_of_floats():
    result = embed_texts(["ab"], embed_fn=lambda texts: [(1, 2)])
    assert type(result) is list
    assert type(result[0]) is list
    assert all(type(x) is float for x in result[0])


# Proves the whole list goes to embed_fn in one call (one batch).
def test_calls_embed_fn_once_with_all_texts():
    calls = []

    def recording_fn(texts):
        calls.append(list(texts))
        return letter_counts(texts)

    embed_texts(["a", "b", "c"], embed_fn=recording_fn)
    assert calls == [["a", "b", "c"]]


# Proves an empty list gives an empty list without calling embed_fn.
def test_empty_list_does_not_call_embed_fn():
    def must_not_be_called(texts):
        raise AssertionError("embed_fn should not be called")

    assert embed_texts([], embed_fn=must_not_be_called) == []


# Proves rag_lab.embedder imports when sentence-transformers is missing,
# i.e. the library is imported inside the function, not at the top.
# (This one already passes; keep it passing when you implement.)
def test_module_imports_without_sentence_transformers(monkeypatch):
    monkeypatch.setitem(sys.modules, "sentence_transformers", None)
    importlib.reload(embedder)
