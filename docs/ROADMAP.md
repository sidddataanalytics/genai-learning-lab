# Roadmap

What's done and what's left, in the order to do it. Each step builds on the one before. Status checked against the code in `src/rag_lab/`.

## Done

- [x] Project skeleton: folders, `pyproject.toml`, `requirements.txt`, smoke test ([LEARNING.md](../LEARNING.md))
- [x] **Download step** (`download.py`): fetch the documents in `data_sources.json`, save PDFs to `data/raw/`, write page-marked text to `data/processed/`
- [x] Stubs, tests and guides for the chunker, embedder, retriever, tools and agent
- [x] Tests run on GitHub for every push and pull request (`.github/workflows/tests.yml`)

## To do

1. [ ] **Run the download for real** on your own machine: `python -m rag_lab.download`, then read `data/processed/bcbs239.txt` to see how clean the text is.
2. [ ] **Chunker** (`chunker.py`): make `tests/test_chunker.py` pass. Guide: [chunking_embeddings.md](chunking_embeddings.md).
3. [ ] **Embedder** (`embedder.py`): uncomment `sentence-transformers` in `requirements.txt`, then make `tests/test_embedder.py` pass. Guide: [chunking_embeddings.md](chunking_embeddings.md).
4. [ ] **Retriever** (`retriever.py`): uncomment `chromadb` in `requirements.txt`, then make `tests/test_retriever.py` pass. Guide: [retrieval.md](retrieval.md).
5. [ ] **First end-to-end run** in a notebook: chunk BCBS 239, build the index, and search it with a few questions. Check by eye that the passages returned make sense.
6. [ ] **Keep the source with each chunk**: record the document name and page number with every chunk, so an answer can point to its source.
7. [ ] **Answer step** (`answer.py`, stub): make `tests/test_answer.py` pass ([answer.md](answer.md)), then send the question and the retrieved passages to a language model, and return the answer with the passages it used. Put any API key in `.env`, never in code, or use a local model.
8. [ ] **Tools** (`tools.py`): make `tests/test_tools.py` pass. Guide: [agent.md](agent.md).
9. [ ] **Agent** (`agent.py`): make `tests/test_agent.py` pass, then connect it to the answer step's model. Guide: [agent.md](agent.md).
10. [ ] **Check quality**: write 10–20 questions about BCBS 239 with the page each answer should come from, and measure how often the right passage is retrieved.
11. [ ] **Add more public sources** to `data_sources.json`, each with its `licence_note`.
12. [ ] **All tests green**: the GitHub check passes once steps 2–4, 8 and 9 are done.
13. [ ] **Choose a licence** for the repository (for example MIT), and update the README status table as each module starts working.
