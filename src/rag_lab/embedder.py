"""Turn chunks of text into embeddings (lists of numbers).

Next step after rag_lab.chunker:

    list of chunks  ->  embed_texts  ->  one vector per chunk
"""


def embed_texts(texts: list[str], embed_fn=None) -> list[list[float]]:
    """Return one embedding (a list of floats) per text, in the same order.

    What is an embedding?
        A list of numbers that stands for the *meaning* of a piece of
        text. The model is trained so that texts with similar meaning
        get similar numbers, even if they use different words: "risk
        data aggregation" and "combining risk figures" end up close
        together. To find chunks that answer a question, you embed the
        question too and look for the closest chunk vectors.

    Arguments:
        texts     the texts to embed, e.g. the chunks from chunk_text.
        embed_fn  optional. A function that takes the whole list of
                  texts and returns one vector per text. Tests pass a
                  small fake here so that no model is downloaded.
                  If None, use the sentence-transformers model
                  "all-MiniLM-L6-v2" (384 numbers per text).

    Rules:
        - Call embed_fn once, with the whole list.
        - An empty list gives an empty list, without calling embed_fn
          or loading the model.
        - Return plain Python lists of floats. The model returns a
          numpy array, and a fake may return ints or tuples, so convert.

    When you implement the default (embed_fn is None):
        import sentence_transformers INSIDE this function, not at the
        top of the file. The rest of the project then still imports
        when that library isn't installed. You must uncomment
        sentence-transformers in requirements.txt yourself at that point.
    """
    raise NotImplementedError("TODO: learner implements this")
