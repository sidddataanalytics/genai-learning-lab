# How this project is organised (and why)

This guide is for someone who knows RPG on AS400 and drag-and-drop tools like Alteryx, but is new to Python projects. Each folder has one job. Keeping those jobs apart is what makes a project easy to grow and test.

This page is about how the project is laid out. For the Python itself (exceptions, `lambda`, type hints, slicing, pytest and reading a test failure), see [docs/PYTHON_BASICS.md](docs/PYTHON_BASICS.md).

## First, what RAG will do (the big picture)

RAG means: **find the relevant passages in your own documents, then give them to an LLM along with the question**, so the answer is based on your documents and not only on what the model memorised.

In Alteryx terms, it's a workflow with two parts:

1. **Prepare once:** Input documents → split into chunks → turn each chunk into numbers (an *embedding*) → store them.
2. **Answer each question:** Take the question → find the most similar chunks → send question + chunks to the LLM → output the answer.

Each folder below supports one part of that flow.

---

## `data/`: the input files

| | |
|---|---|
| **Plain meaning** | The documents the RAG system will search. |
| **AS400 analogy** | Like a library of physical files (PFs) holding your source data. |
| **Alteryx analogy** | The files your Input Data tool points at. |

It has two subfolders:

- **`data/raw/`**: documents exactly as you downloaded them (PDFs, text files). **Never edit these.** If something goes wrong, you can always start again from the originals, just as you keep a production file untouched and work on a copy.
- **`data/processed/`**: what your code produces from `raw/`, such as cleaned text or the document split into chunks. You can delete and rebuild this folder at any time.

These files aren't uploaded to GitHub (see `.gitignore`), because data can be large or private. The empty `.gitkeep` files exist only so Git keeps the empty folders.

---

## `src/`: the program itself

| | |
|---|---|
| **Plain meaning** | The reusable Python code: the actual logic. |
| **AS400 analogy** | Your QRPGLESRC source file. Each `.py` file is like a source member, and a **function** is like a subprocedure. |
| **Alteryx analogy** | A finished, saved workflow or macro that you trust and reuse. |

The code lives in `src/rag_lab/`. In Python, a folder of code files is called a **package**, and `rag_lab` is the package's name. The `__init__.py` file marks the folder as a package. For now it only holds a version number.

Each step of the RAG flow has its own file here: `download.py`, `chunker.py`, `embedder.py`, `retriever.py` and `answer.py`, plus `tools.py` and `agent.py` for the agent. That's the same as building a workflow from separate tools instead of one huge tool. The [README's status table](README.md#status) shows which ones work so far.

**Why put it under `src/` and not at the top?** Code under `src/` can't be imported by accident just because you happen to be in the project folder. To use it from a notebook or with `python -m rag_lab.download`, you *install* the package once (`pip install -e .`), and then it works the same way from anywhere. The `-e` means "editable": when you change a file, the change takes effect straight away and you don't need to reinstall.

One exception: `pytest` doesn't need the install step. The line `pythonpath = ["src"]` in `pyproject.toml` tells pytest to look in `src/` by itself. So passing tests don't prove the install worked. Running `python -m rag_lab.download` does.

---

## `tests/`: automatic checks

| | |
|---|---|
| **Plain meaning** | Small programs that check that the code in `src/` gives the right answers. |
| **AS400 analogy** | The test data and test runs you'd do before promoting a program to production, but automated, so they run in seconds every time. |
| **Alteryx analogy** | The Test tool or a Browse tool you check by eye, turned into a rule the computer checks for you. |

Each module in `src/rag_lab/` has its own test file: `test_download.py` for `download.py`, `test_chunker.py` for `chunker.py`, and so on. The first one, `test_smoke.py`, only checks that the package can be loaded. A "smoke test" means: switch it on and see whether smoke comes out.

You run all the tests with the command `pytest`. It finds every file named `test_*.py` and runs every function named `test_*`. Each test uses `assert`, which means "this must be true, or report a failure".

**Why this matters for RAG:** when you change how documents are split, a test can tell you straight away whether you broke something that used to work.

---

## `notebooks/`: the scratchpad

| | |
|---|---|
| **Plain meaning** | Jupyter notebooks for trying ideas step by step and seeing the results. |
| **AS400 analogy** | Running ad-hoc queries in STRSQL or debugging step by step, to explore before writing the real program. |
| **Alteryx analogy** | The canvas while you're still experimenting, with a Browse tool after each step. |

A notebook (`.ipynb` file) is made of **cells**. You run one cell at a time and see its output underneath, much like checking the output of each tool in Alteryx.

**The working rule:** explore in a notebook. Once some code works and you'll need it again, move it into `src/` as a function and write a test for it. The notebook then *imports* that function instead of holding its own copy. Notebooks are for learning; `src/` is for keeping.

---

## The files at the top level

| File | Plain meaning | Analogy |
|---|---|---|
| `requirements.txt` | The list of outside libraries this project needs. `pip install -r requirements.txt` installs them all. | Like the library list (`*LIBL`) a job needs, or the add-ins an Alteryx workflow depends on. |
| `pyproject.toml` | Project settings: its name, where the code lives (`src/`), and how tests should run. | Like a job description or the compile options on a program. |
| `.env.example` | A template showing which secret keys the project may need, with no real values in it. | Like a sign-on template with the password field left blank. |
| `.env` | *(You create it.)* Your real keys. Never committed. | Your actual password: kept private. |
| `.gitignore` | Files and folders Git should never upload (secrets, data, the `.venv` folder). | An exclusion list. |
| `.venv/` | *(Created during setup.)* This project's private copy of Python and its libraries. | A separate library for one application, so it doesn't clash with others. |

---

## Why the libraries are commented out in `requirements.txt`

The RAG libraries are listed but commented out with `#`. Switch each one on when the course reaches that topic, so you always know why each library is there. So far two of the RAG libraries are switched on, for the download step: `requests` (fetches files from the internet) and `pypdf` (reads text out of PDFs).

---

## Step 1: downloading the documents (`src/rag_lab/download.py`)

| | |
|---|---|
| **Plain meaning** | Fetch the public documents, keep the originals, and turn each PDF into plain text that later steps can read. |
| **AS400 analogy** | A nightly batch job that receives files from outside, copies each one into a staging PF as received, then a second program converts it into a flat file the rest of the system can read. |
| **Alteryx analogy** | The Download tool followed by an Input Data tool and a Data Cleansing tool: the very first tools on the canvas, before any analysis. |

### Where it sits in the RAG flow

This is the start of the **"prepare once"** part from the big picture above:

```
data_sources.json ─► download ─► data/raw/*.pdf ─► pdf_to_text ─► data/processed/*.txt ─► (next: split into chunks)
```

An LLM can't search a PDF directly. The flow needs plain text first, so this step does that one job, and the next step (chunking) starts from the `.txt` files.

### The four functions

Each function does one job, like one tool on an Alteryx canvas or one subprocedure in an RPG program:

| Function | What it does | Analogy |
|---|---|---|
| `load_sources(path)` | Reads `data_sources.json`, the list of documents to fetch, and checks each entry has `name`, `url` and `licence_note`. | Reading a control file, or a Text Input tool holding the list of URLs. |
| `download_source(source, out_dir)` | Saves one file into `data/raw/`. If it's already there, it skips it. | A job that checks whether today's file was already received before fetching it again. |
| `pdf_to_text(pdf_path)` | Returns the text of a PDF as a list, one item per page. | Converting a spooled file into a flat file, page by page. |
| `save_clean_text(pages, name, out_dir)` | Lightly tidies the text and writes `data/processed/<name>.txt`, with a `--- page N ---` line before each page. | An Output Data tool writing the cleaned result. |

`main()` runs those four for every source. You start it with `python -m rag_lab.download`. The `-m` means "run this module from the installed package", much like `CALL PGM(...)` runs a compiled program by name.

### Ideas worth noticing

- **Safe to re-run.** Because existing files are skipped, running the command twice gives the same result and doesn't download again. Batch jobs are designed the same way, so a restart after a failure doesn't duplicate work. (The technical word is *idempotent*.)
- **Raw stays raw.** The PDF in `data/raw/` is never changed. If you improve the cleaning later, just delete `data/processed/` and run again.
- **Pages are kept.** The page markers let a later step say "this answer came from page 12", which matters when you need to check an answer against a regulation.
- **Sources are data, not code.** To add a document you edit `data_sources.json`, not the Python. That's like adding a row to a control table instead of changing the program.

### How the tests avoid the internet

`tests/test_download.py` never downloads anything. Tests that depend on a website would fail whenever the site is slow or down, which tells you nothing about *your* code.

- To test downloading, the test swaps `requests.get` for a fake that returns a few made-up bytes. pytest's `monkeypatch` does the swap for one test only. In AS400 terms, it's like pointing a program at a test library containing a stub instead of the real one.
- To test PDF reading, the test builds a tiny two-page PDF inside a temporary folder (`tmp_path`), then checks the text comes back page by page.
