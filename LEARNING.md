# How this project is organised (and why)

This guide is for someone who knows RPG on AS400 and drag-and-drop tools like Alteryx, but is new to Python projects. Each folder has one job. Keeping those jobs apart is what makes a project easy to grow and test.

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

Later, each step of the RAG flow becomes its own file here, for example `load.py`, `chunk.py`, `embed.py` and `retrieve.py`. That's the same as building a workflow from separate tools instead of one huge tool.

**Why put it under `src/` and not at the top?** It forces you to *install* the package (`pip install -e .`) before using it. Your tests and notebooks then use the code the same way any other program would, which catches mistakes early. The `-e` means "editable": when you change a file, the change takes effect straight away and you don't need to reinstall.

---

## `tests/`: automatic checks

| | |
|---|---|
| **Plain meaning** | Small programs that check that the code in `src/` gives the right answers. |
| **AS400 analogy** | The test data and test runs you'd do before promoting a program to production, but automated, so they run in seconds every time. |
| **Alteryx analogy** | The Test tool or a Browse tool you check by eye, turned into a rule the computer checks for you. |

There's one test so far, `test_smoke.py`. It only checks that the package can be loaded. A "smoke test" means: switch it on and see whether smoke comes out.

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

For now only three tools are active: `pytest` (tests), `jupyterlab` (notebooks) and `python-dotenv` (reads `.env`). The RAG libraries are listed but commented out with `#`. Switch each one on when the course reaches that topic, so you always know why each library is there.
