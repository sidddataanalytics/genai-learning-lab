"""Split long text into smaller, overlapping pieces ("chunks").

This is the next RAG "prepare once" step after rag_lab.download:

    data/processed/<name>.txt  ->  chunk_text  ->  list of chunks
"""


def chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Cut `text` into pieces of at most `chunk_size` characters.

    Why split at all?
        A full document is far too long to send to an LLM with every
        question, and one embedding of a whole document blurs all its
        topics together. Small chunks let the search find the one
        passage that answers the question, and only that passage is
        sent to the LLM.

    What the two numbers mean:
        chunk_size  the most characters one chunk may hold.
        overlap     how many characters each chunk repeats from the end
                    of the chunk before it. This stops a sentence that
                    falls on a boundary from being cut in half and lost:
                    it appears whole in at least one chunk, as long as
                    it is no longer than `overlap`.

        Example: text "abcdefghij", chunk_size 4, overlap 2
                 -> ["abcd", "cdef", "efgh", "ghij"]
                 Each new chunk starts chunk_size - overlap = 2
                 characters after the previous one.

    Rules:
        - No chunk is empty.
        - Each chunk after the first starts with the last `overlap`
          characters of the chunk before it.
        - The final chunk may be shorter than chunk_size.
        - Stop once a chunk reaches the end of the text, so the last
          chunk always adds new text.
        - Empty text ("") gives an empty list [].
        - chunk_size <= 0, or overlap >= chunk_size, raises ValueError
          (otherwise the window would never move forward).

    Returns the chunks in their original order.
    """
    raise NotImplementedError("TODO: learner implements this")
