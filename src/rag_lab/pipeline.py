"""The whole RAG flow in two calls: build the knowledge base, then ask.

    build_knowledge_base:  texts  ->  chunk_text  ->  build_index         -> number of chunks
    ask:                   question  ->  search  ->  answer_question      -> answer + sources

Each function only joins steps that already exist in other modules:

    rag_lab.chunker.chunk_text(text, chunk_size, overlap)
    rag_lab.retriever.build_index(chunks, embed_fn=..., collection_name=...)
        (which calls rag_lab.embedder.embed_texts for the vectors)
    rag_lab.retriever.search(query, k=..., embed_fn=..., collection_name=...)
        (which embeds the question the same way)
    rag_lab.answer.answer_question(question, passages, llm)

AS400 analogy: a job stream. A CL program that runs the steps of a batch
job in order (CALL CHUNK, CALL EMBED, CALL STORE), each step reading
what the step before it wrote. The CL program itself does no work of
its own; it only passes the right parameters along and lets errors from
any step stop the job.

Alteryx analogy: a master workflow that chains finished macros: a
Chunk macro, then an Index macro for "prepare once", and a Search macro
then an Answer macro for each question. The workflow is only the
connections between them.

Import the other project modules INSIDE each function, as in
rag_lab.cli, so this file still imports when chromadb or
sentence-transformers isn't installed.

Unlike rag_lab.cli, these functions don't print friendly messages or
return exit codes. They let errors through (ValueError, LookupError),
so a caller such as the command line or a test can decide what to do.
"""


def build_knowledge_base(
    texts: list[str],
    embed_fn,
    chunk_size: int = 500,
    overlap: int = 50,
    collection_name: str = "docs",
) -> int:
    """Chunk every text, store all the chunks, and return how many were stored.

    Arguments:
        texts            the documents, as plain text, e.g. the contents
                         of data/processed/*.txt.
        embed_fn         the embedding function, passed on unchanged to
                         build_index. None means the real model; tests
                         pass a fake.
        chunk_size       passed to chunk_text.
        overlap          passed to chunk_text.
        collection_name  passed to build_index: which index to build.

    Rules:
        - An empty texts list raises ValueError. Check this first,
          before chunking anything.
        - Cut each text with
          rag_lab.chunker.chunk_text(text, chunk_size, overlap), and
          put all the chunks into one list, in the order of the texts.
          Bad chunk_size or overlap values raise ValueError from
          chunk_text; let that through.
        - Store them with ONE call:
          rag_lab.retriever.build_index(chunks, embed_fn=embed_fn,
          collection_name=collection_name). Building again with the same
          name replaces the old index (build_index's own rule). If every
          text was empty, there are no chunks, and build_index raises
          ValueError; let that through.
        - Return the number of chunks stored.

    Worked example:
        texts = ["<110 characters>", "<90 characters>"],
        chunk_size = 80, overlap = 20
        chunk_text gives 2 chunks for each text (the second chunk starts
        80 - 20 = 60 characters in), so 4 chunks go to build_index in
        one call, and the result is 4.
    """
    raise NotImplementedError("TODO: learner implements this")


def ask(question: str, embed_fn, llm, k: int = 3, collection_name: str = "docs") -> str:
    """Answer a question from the knowledge base, with the sources it used.

    Arguments:
        question         the user's question.
        embed_fn         the embedding function. Use the SAME one that
                         built the knowledge base: vectors from two
                         different models can't be compared.
        llm              the language model, a function that takes one
                         prompt string and returns the reply (the llm
                         contract in rag_lab.answer). Tests pass a fake.
        k                how many passages to retrieve.
        collection_name  which index to search.

    Rules:
        - Get the passages with ONE call:
          rag_lab.retriever.search(question, k=k, embed_fn=embed_fn,
          collection_name=collection_name).
        - Return rag_lab.answer.answer_question(question, passages, llm)
          unchanged: the answer followed by its "Sources:" list.
        - An empty question, or one of only spaces, raises ValueError,
          and llm is never called. search already raises ValueError for
          an empty query before doing anything else, so letting that
          error through is enough.
        - Asking before the knowledge base was built raises LookupError
          (from search). Let it through.
    """
    raise NotImplementedError("TODO: learner implements this")
