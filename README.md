# genai-learning-lab

A learning project for the BITS Pilani GenAI programme. The goal is a small **Retrieval-Augmented Generation (RAG)** assistant that answers questions about public banking-regulation and data-governance documents, such as the Basel Committee's BCBS 239, and shows the source passage each answer is based on. It's a work in progress, built step by step while learning: so far only the download step works, and the later steps are documented stubs with tests, waiting to be implemented. Nothing here is production software.

> New to this layout? Read [LEARNING.md](LEARNING.md) first. What's left to do is in [docs/ROADMAP.md](docs/ROADMAP.md).

## Status

Checked against the code in `src/rag_lab/`. A **stub** has a docstring and tests, but its function body only raises `NotImplementedError`.

| Module | What it does | Status | Guide |
|---|---|---|---|
| `download.py` | Downloads the documents in `data_sources.json` and turns each PDF into page-marked text | **working** | [LEARNING.md](LEARNING.md#step-1-downloading-the-documents-srcrag_labdownloadpy) |
| `chunker.py` | Splits text into overlapping chunks | stub (not yet implemented) | [docs/chunking_embeddings.md](docs/chunking_embeddings.md) |
| `embedder.py` | Turns text into embeddings (vectors) | stub (not yet implemented) | [docs/chunking_embeddings.md](docs/chunking_embeddings.md) |
| `retriever.py` | Stores vectors in a local Chroma store and finds the closest chunks | stub (not yet implemented) | [docs/retrieval.md](docs/retrieval.md) |
| `tools.py` | Calculator and document-search tools for the agent | stub (not yet implemented) | [docs/agent.md](docs/agent.md) |
| `agent.py` | Loop in which a language model chooses tools, then answers | stub (not yet implemented) | [docs/agent.md](docs/agent.md) |

There's no module yet that sends the question and the retrieved passages to a language model to write the final answer. That step is in the roadmap.

## How it fits together

The working step is green, stubs are yellow with dashed borders, and the answer step that hasn't been started is grey with a dotted border.

```mermaid
flowchart LR
    subgraph prepare["Prepare once"]
        DOCS["Public documents<br/>(data_sources.json)"] --> DL["download<br/>working"]
        DL --> TXT["Clean text<br/>data/processed/*.txt"]
        TXT --> CH["chunker<br/>stub"]
        CH --> EM1["embedder<br/>stub"]
        EM1 --> VS[("Vector store<br/>retriever.build_index<br/>stub")]
    end

    subgraph ask["For each question"]
        Q["Question"] --> EM2["embedder<br/>stub"]
        EM2 --> RET["retriever.search<br/>stub"]
        RET -. optional .-> AG["agent + tools<br/>stub"]
        RET --> ANS["Answer with<br/>source passages<br/>not started"]
        AG -.-> ANS
    end

    VS --> RET

    classDef working fill:#d4edda,stroke:#2e7d32,color:#1b1b1b
    classDef stub fill:#fff3cd,stroke:#b8860b,stroke-dasharray:5 3,color:#1b1b1b
    classDef todo fill:#eeeeee,stroke:#888888,stroke-dasharray:2 2,color:#1b1b1b
    class DL working
    class CH,EM1,VS,EM2,RET,AG stub
    class ANS todo
```

## Folder layout

```
genai-learning-lab/
├── data/
│   ├── raw/          # original documents, untouched (not committed to Git)
│   └── processed/    # cleaned or split text made from raw/ (not committed)
├── docs/             # guides for each step, and the roadmap
├── notebooks/        # Jupyter notebooks for trying ideas
├── src/rag_lab/      # the reusable Python code (the "real" program)
├── tests/            # automatic checks that the code in src/ works
├── data_sources.json # list of public documents to download
├── requirements.txt  # list of Python libraries to install
├── pyproject.toml    # project settings (name, where the code lives, test setup)
├── .env.example      # template for secret keys; copy it to .env
└── .github/workflows/tests.yml  # runs pytest on GitHub for every push and pull request
```

## Setup (WSL 2 Ubuntu)

Run these from the project folder.

1. Create a virtual environment, a private set of libraries just for this project:

   ```bash
   python3 -m venv .venv
   ```

2. Switch it on (do this in every new terminal):

   ```bash
   source .venv/bin/activate
   ```

3. Install the libraries:

   ```bash
   pip install -r requirements.txt
   ```

4. Make `src/rag_lab` importable from anywhere in the project:

   ```bash
   pip install -e .
   ```

5. Check that everything works:

   ```bash
   pytest
   ```

   The download and smoke tests pass. Tests for the stub modules fail with `NotImplementedError: TODO: learner implements this` until each module is written, and `tests/test_retriever.py` is skipped until `chromadb` is installed. The same tests run on GitHub for every push and pull request (see `.github/workflows/tests.yml`), so that check also shows as failing until the stubs are implemented.

6. Optional: start the notebook editor:

   ```bash
   jupyter lab
   ```

## Secrets

If you need an API key, copy `.env.example` to `.env` and put the key there. `.env` is listed in `.gitignore`, so Git never uploads it.

## Data

Use only public documents (for example, Wikipedia articles or public reports). Files in `data/raw/` and `data/processed/` stay on your machine and are not committed.

The documents to fetch are listed in `data_sources.json`. To download them and turn each PDF into text, run:

```bash
python -m rag_lab.download
```

PDFs go to `data/raw/` and text files (one per document, with a `--- page N ---` line before each page) go to `data/processed/`. A file that's already in `data/raw/` isn't downloaded again.

**To add a source**, add another entry to the list in `data_sources.json` with the same three fields:

```json
{
  "name": "short-name-used-for-the-txt-file",
  "url": "https://example.org/public-document.pdf",
  "licence_note": "Who published it and what its terms allow"
}
```

Only add documents that are publicly available, and record their terms in `licence_note`.

## Limitations and responsible use

- **Check every answer against its source.** A RAG system can pick the wrong passage, and a language model can misread a passage or state things it doesn't contain. That's why the goal is to show the source passage with each answer: read it before relying on the answer.
- **Public documents only.** The sources are publicly available documents, listed with their terms in `data_sources.json`. The documents themselves aren't stored in this repository. Don't add private, confidential or customer data.
- **Not legal, regulatory or compliance advice.** This is a learning project. For decisions, use the official text from the publisher and qualified professional advice.
- **Built with AI assistance.** Parts of this repository were written with an AI coding assistant (Claude Code): the project structure, the download step, the stubs, the tests and the guides. The stub modules are being implemented by hand as part of the course.
