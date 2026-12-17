"""Store text chunks in a vector store and find the ones closest to a question.

This is the step between "turn chunks into numbers" and "ask the LLM":

    prepare once:   chunks ─► embed_fn ─► vectors ─► build_index ─► Chroma collection
    each question:  query  ─► embed_fn ─► vector  ─► search      ─► top-k chunks

What a vector store is
----------------------
An *embedding* turns a piece of text into a list of numbers (a *vector*),
for example 384 numbers for one chunk. A *vector store* is a database whose
main job is to keep those vectors next to the original text and, given a new
vector, quickly return the stored ones that lie nearest to it.

Here the vector store is Chroma, running locally: no server, no account and
no API key. It saves its files in a folder (``CHROMA_PATH``). Inside it,
data is grouped into *collections*, much like tables in a database.

What "closest in meaning" means
-------------------------------
A good embedding model puts texts with similar meaning at nearby points:
"car insurance claim" and "motor policy payout" end up close together even
though they share no words. "Closest" is measured as a *distance* between two
vectors (Chroma uses squared Euclidean distance unless told otherwise).
Smaller distance means more similar. ``search`` returns the ``k`` chunks
with the smallest distance to the question's vector, nearest first.

The meaning is only as good as ``embed_fn``. The tests use a fake one that
counts letters, so for them "closest" just means "uses similar letters".

chromadb is imported INSIDE each function, so ``import rag_lab.retriever``
works even before chromadb is installed.
"""

from pathlib import Path

# Where the local Chroma database is saved. It sits under data/processed/
# because it can always be rebuilt from the chunks (and Git already ignores
# that folder). Tests point this at a temporary folder instead.
CHROMA_PATH = Path("data/processed/chroma")


def build_index(chunks: list[str], embed_fn=None, collection_name: str = "docs") -> None:
    """Embed every chunk and save it, with its vector, in a Chroma collection.

    Args:
        chunks: The pieces of text to make searchable.
        embed_fn: Any function that takes a list of strings and returns a
            list of vectors (one list of numbers per string, same order).
            If None, use the embedder in ``rag_lab.embedder``.
        collection_name: Which Chroma collection to write into. Different
            names keep different sets of documents apart.

    Rules:
        - Use a local, on-disk Chroma client at ``CHROMA_PATH``.
        - Running it again with the same collection name replaces what was
          there, so re-running gives the same result (no duplicates).
        - Every chunk needs a unique id; its position in the list is enough.
        - Store the original text with each vector, so ``search`` can
          return text and not just numbers.
    """
    raise NotImplementedError("TODO: learner implements this")


def search(query: str, k: int = 3, embed_fn=None, collection_name: str = "docs") -> list[str]:
    """Return the ``k`` stored chunks closest in meaning to ``query``.

    Args:
        query: The question or search text.
        k: How many chunks to return at most.
        embed_fn: Must be the same kind of function used in ``build_index``
            (vectors from different models can't be compared). If None, use
            the embedder in ``rag_lab.embedder``.
        collection_name: Which Chroma collection to search.

    Returns:
        A list of chunk texts, nearest first.

    Rules:
        - An empty query ("" or only spaces) raises ``ValueError``.
        - If ``k`` is larger than the number of stored chunks, return all
          of them (no error, no padding).
        - Searching a collection that hasn't been built yet raises
          ``LookupError`` with a message telling the user to run
          ``build_index`` first.
    """
    raise NotImplementedError("TODO: learner implements this")
