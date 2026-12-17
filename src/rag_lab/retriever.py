"""Store chunk embeddings in a vector store and search them by meaning.

Next step after rag_lab.embedder:

    chunks  ->  build_index  ->  Chroma collection on disk
    question  ->  search  ->  the k chunks closest in meaning

What is a vector store?
    A database built for one kind of lookup: "give me the stored rows
    whose vectors are nearest to this vector". Each row holds an id,
    the chunk's text and its embedding. An ordinary database finds rows
    whose key EQUALS a value; a vector store finds rows whose vector is
    CLOSEST to a value, even when no row matches exactly.

    Here the vector store is Chroma, running locally inside your Python
    program (no server, no account, no API key). It keeps its files in
    CHROMA_DIR, so an index built once can be searched again later.

What does "closest in meaning" mean?
    Every chunk was turned into a vector by the embedder, and texts with
    similar meaning get vectors pointing in similar directions. The
    question is embedded the same way. "Closest" then means the smallest
    distance between the question's vector and a chunk's vector. Use
    cosine distance: it compares the direction of two vectors and
    ignores their length, so a long chunk and a short question about
    the same topic still count as close.
"""

from pathlib import Path

# Folder where Chroma keeps its files, relative to the folder you run
# from (the project folder). Tests point this at a temporary folder.
CHROMA_DIR = Path("data/chroma")


def build_index(chunks: list[str], embed_fn=None, collection_name: str = "docs") -> None:
    """Embed every chunk and store it in the Chroma collection collection_name.

    Arguments:
        chunks           the texts to store, e.g. the output of chunk_text.
        embed_fn         optional. A function that takes a list of texts
                         and returns one vector per text. Tests pass a
                         small fake here. If None, use the real model
                         through rag_lab.embedder.embed_texts.
        collection_name  the name of the collection (like a file name).
                         Different names keep different indexes apart.

    Rules:
        - An empty chunks list raises ValueError: there is nothing to
          search afterwards.
        - Building again with the same collection_name REPLACES what was
          there. Running the build twice must not store every chunk twice.
        - Get the vectors from rag_lab.embedder.embed_texts(chunks,
          embed_fn=embed_fn), so both the fake and the real model go
          through one place.
        - Give Chroma the vectors yourself. If you give it only the
          texts, Chroma embeds them with its OWN default model, which is
          a download and not the model you chose.
        - Every stored item needs a unique id, e.g. "chunk-0", "chunk-1".
        - Ask Chroma to compare vectors by cosine distance when you
          create the collection (look up the collection "space" setting
          in the Chroma docs).

    When you implement this:
        import chromadb and rag_lab.embedder INSIDE this function, not at
        the top of the file, so the project still imports when chromadb
        isn't installed. Open the store with a persistent client pointed
        at CHROMA_DIR. You must uncomment chromadb in requirements.txt
        yourself at that point.
    """
    raise NotImplementedError("TODO: learner implements this")


def search(query: str, k: int = 3, embed_fn=None, collection_name: str = "docs") -> list[str]:
    """Return the texts of the k chunks closest in meaning to query, closest first.

    Arguments:
        query            the question, in plain words.
        k                how many chunks to return.
        embed_fn         the same kind of function as for build_index.
                         Use the SAME one that built the index: vectors
                         from two different models can't be compared.
        collection_name  which collection to search.

    Rules:
        - An empty query, or one that is only spaces, raises ValueError.
          Check this before doing anything else.
        - k smaller than 1 raises ValueError.
        - If k is larger than the number of stored chunks, return all of
          them (still closest first), without an error.
        - Searching a collection that was never built raises LookupError
          with a message telling the user to run build_index first.
          Chroma raises its own error for a missing collection; catch it
          and raise the clear one instead.
        - Embed the query with rag_lab.embedder.embed_texts([query],
          embed_fn=embed_fn) and give Chroma that vector, not the text.

    When you implement this:
        the same import rule as build_index: import chromadb and
        rag_lab.embedder INSIDE the function.
    """
    raise NotImplementedError("TODO: learner implements this")
