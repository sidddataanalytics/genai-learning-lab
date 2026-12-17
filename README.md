# genai-learning-lab

A learning project for the BITS Pilani GenAI programme. The goal is a small **Retrieval-Augmented Generation (RAG)** assistant that answers questions about public banking-regulation and data-governance documents, such as the Basel Committee's BCBS 239, and shows the source passage each answer is based on. It's a work in progress, built step by step while learning: so far only the download step works, and the later steps are documented stubs with tests, waiting to be implemented. Nothing here is production software.

> New to this layout? Read [LEARNING.md](LEARNING.md) first. New to Python? [docs/PYTHON_BASICS.md](docs/PYTHON_BASICS.md) explains the Python the exercises need. What's left to do is in [docs/ROADMAP.md](docs/ROADMAP.md).

## Status

Checked against the code in `src/rag_lab/`. A **stub** has a docstring and tests, but its function body only raises `NotImplementedError`.

| Module | What it does | Status | Guide |
|---|---|---|---|
| `download.py` | Downloads the documents in `data_sources.json` and turns each PDF into page-marked text | **working** | [LEARNING.md](LEARNING.md#step-1-downloading-the-documents-srcrag_labdownloadpy) |
| `chunker.py` | Splits text into overlapping chunks | stub (not yet implemented) | [docs/chunking_embeddings.md](docs/chunking_embeddings.md) |
| `embedder.py` | Turns text into embeddings (vectors) | stub (not yet implemented) | [docs/chunking_embeddings.md](docs/chunking_embeddings.md) |
| `retriever.py` | Stores vectors in a local Chroma store and finds the closest chunks | stub (not yet implemented) | [docs/retrieval.md](docs/retrieval.md) |
| `tools.py` | Calculator and document-search tools for the agent | stub (not yet implemented) | [docs/agent.md](docs/agent.md) |
| `answer.py` | Sends the question and retrieved passages to a language model and returns the answer with its sources | stub (not yet implemented) | [docs/answer.md](docs/answer.md) |
| `agent.py` | Optional: a loop in which a language model chooses tools, then answers | stub (not yet implemented) | [docs/agent.md](docs/agent.md) |

## How it fits together

The working step is green, and stubs are yellow with dashed borders.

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
        RET --> ANS["answer<br/>with source passages<br/>stub"]
        AG -.-> ANS
    end

    VS --> RET

    classDef working fill:#d4edda,stroke:#2e7d32,color:#1b1b1b
    classDef stub fill:#fff3cd,stroke:#b8860b,stroke-dasharray:5 3,color:#1b1b1b
    class DL working
    class CH,EM1,VS,EM2,RET,AG,ANS stub
```

## Folder layout

```
genai-learning-lab/
├── data/
│   ├── raw/          # original documents, untouched (not committed to Git)
│   ├── processed/    # cleaned or split text made from raw/ (not committed)
│   └── chroma/       # the vector store, created once the retriever runs (not committed)
├── docs/             # guides for each step, and the roadmap
│   └── PYTHON_BASICS.md  # the Python the exercises need, explained
├── notebooks/        # Jupyter notebooks: one concept notebook per step (01 to 04)
├── src/rag_lab/      # the reusable Python code (the "real" program)
├── tests/            # automatic checks that the code in src/ works
├── LEARNING.md       # how the project is organised, with AS400 and Alteryx analogies
├── data_sources.json # list of public documents to download
├── requirements.txt  # list of Python libraries to install
├── pyproject.toml    # project settings (name, where the code lives, test setup)
├── .env.example      # template for secret keys; copy it to .env
└── .github/workflows/tests.yml  # runs pytest on GitHub for pull requests and pushes to main
```

## Setup (WSL 2 Ubuntu)

### Before you start

A fresh Ubuntu install has Python, but not the parts needed to make a virtual environment or install libraries. Install them, and Git, once:

```bash
sudo apt update
```

```bash
sudo apt install python3-venv python3-pip git
```

Check your Python version. It must be **3.10 or newer** (Ubuntu 22.04 has 3.10, and 24.04 has 3.12):

```bash
python3 --version
```

Get a copy of the project, then move into its folder. This folder is "the project folder" in the rest of this README:

```bash
git clone https://github.com/sidddataanalytics/genai-learning-lab.git
```

```bash
cd genai-learning-lab
```

### Steps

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

   Today, **13 tests pass**: all of `tests/test_download.py` and `tests/test_smoke.py` (the working code), plus one test each in `test_embedder.py` and `test_tools.py` that check rules the stubs already meet. The rest are the expected stub failures: each one ends with `NotImplementedError: TODO: learner implements this` until you write that module. The last line also says `1 skipped`: that's `tests/test_retriever.py`, which is skipped until `chromadb` is installed.

   The same tests run on GitHub for every pull request and every push to `main` (see `.github/workflows/tests.yml`), in two parts. **Working code** runs only the download and smoke tests, and must pass. **Learner progress** runs everything, and is allowed to fail while the stubs are unfinished.

6. Optional: start the notebook editor:

   ```bash
   jupyter lab
   ```

## Secrets

If you need an API key, copy `.env.example` to `.env` and put the key there. `.env` is listed in `.gitignore`, so Git never uploads it.

## Data

Use only public documents (for example, Wikipedia articles or public reports). Files in `data/raw/` and `data/processed/` stay on your machine and are not committed.

The documents to fetch are listed in `data_sources.json`. To download them and turn each PDF into text, run this **from the project folder** (the paths inside it are relative to where you run it, so it fails with `FileNotFoundError` from anywhere else):

```bash
python -m rag_lab.download
```

PDFs go to `data/raw/` and text files (one per document, with a `--- page N ---` line before each page) go to `data/processed/`. A file that's already in `data/raw/` isn't downloaded again, unless it isn't a real PDF.

For a URL ending in `.pdf`, the download is checked before it's saved: if the site sends a web page instead (which happens when a publisher moves a file), it stops with `got a web page, not a PDF: check the URL in data_sources.json`. If an earlier run left `data/raw/bcbs239.pdf` behind, you can delete it: the BCBS 239 URL changed, and that file is a saved web page, not the PDF.

**To add a source**, add another entry to the list in `data_sources.json`. `name`, `url` and `licence_note` are required; `terms_url` and `retrieved` are optional but recommended, so the terms can be checked later:

```json
{
  "name": "short-name-used-for-the-txt-file",
  "url": "https://example.org/public-document.pdf",
  "terms_url": "https://example.org/terms",
  "retrieved": "2026-12-17",
  "licence_note": "Who published it and what its terms allow"
}
```

Only add documents that are publicly available, and record their terms in `licence_note`: what use is allowed, and how much may be quoted.

## Notebooks and saved outputs

A Jupyter notebook (`.ipynb` file) saves more than your code. Each cell's **output** (printed text, tables, error messages) is stored inside the same file, so committing the notebook commits the output too. On a public repository, anyone can read it.

| | |
|---|---|
| **Plain meaning** | The notebook file carries the results of its last run, not only the code. |
| **AS400 analogy** | As if a source member kept the spooled output of its last test run inside it. Promote the member, and whatever that run printed (customer records, library paths, a password in a job log) goes with it. |
| **Alteryx analogy** | Like exporting a workflow as a package (`.yxzp`) with its input files bundled in: you meant to share the workflow, but the data travels with it. |

What can end up in an output:

- **Document text.** A cell that prints chunks of BCBS 239 saves that text in the file. The BIS terms allow only limited extracts (see `data_sources.json`).
- **File paths.** Error messages often show your home folder, such as `/home/<your-user>/...`.
- **Keys.** A key printed while debugging stays in the file even after you delete the `print`.

**Before committing a notebook, clear its outputs.** In JupyterLab, use **Edit → Clear Outputs of All Cells**, then save. In VS Code, click **Clear All Outputs** in the notebook toolbar, then save.

To have Git do it for you, install `nbstripout` once in the project folder, with the virtual environment switched on:

```bash
pip install nbstripout
```

```bash
nbstripout --install
```

From then on, Git strips outputs from notebooks as they are committed. Your copy on disk keeps its outputs, so you can still see them.

The notebooks already in `notebooks/` contain a few short outputs from their examples: short sentences written for the notebooks (not text from the PDF), numbers and fake model replies. There are no paths or keys in them, so they are left as they are.

## Limitations and responsible use

- **Check every answer against its source.** A RAG system can pick the wrong passage, and a language model can misread a passage or state things it doesn't contain. That's why the goal is to show the source passage with each answer: read it before relying on the answer.
- **Public documents only.** The sources are publicly available documents, listed with their terms in `data_sources.json`. The documents themselves aren't stored in this repository. Don't add private, confidential or customer data.
- **Not legal, regulatory or compliance advice.** This is a learning project. For decisions, use the official text from the publisher and qualified professional advice.
- **Built with AI assistance.** Parts of this repository were written with an AI coding assistant (Claude Code): the project structure, the download step, the stubs, the tests and the guides. The stub modules are being implemented by hand as part of the course.
