# Next steps for me: working on my own machine (WSL 2 Ubuntu)

A checklist, in order, for carrying on in WSL with VS Code. Tick each box as you go. Run every command from the project folder, unless a step says otherwise.

More detail: [README.md](../README.md#setup-wsl-2-ubuntu) (setup), [LEARNING.md](../LEARNING.md) (folders), [ROADMAP.md](ROADMAP.md) (everything left), [chunking_embeddings.md](chunking_embeddings.md) (the chunker and embedder guide).

---

## Part 1: get the project running

- [ ] **1. Install the system tools (once per machine).**

  ```bash
  sudo apt update
  ```

  ```bash
  sudo apt install python3-venv python3-pip git
  ```

  Ubuntu's Python can't make virtual environments without these: like installing the licensed programs before you can compile.

- [ ] **2. Check the Python version is 3.10 or newer.**

  ```bash
  python3 --version
  ```

  `pyproject.toml` asks for 3.10 or newer, as a program can need a minimum OS release.

- [ ] **3. Clone the project and go into its folder.** (Run this from your home folder; this folder is "the project folder" from now on.)

  ```bash
  git clone https://github.com/sidddataanalytics/genai-learning-lab.git
  ```

  ```bash
  cd genai-learning-lab
  ```

  It copies the whole repository to your machine, like restoring a library from a save file.

- [ ] **4. Create the virtual environment (once).**

  ```bash
  python3 -m venv .venv
  ```

  It's a private set of libraries for this project only, like a separate library for one application, so nothing clashes.

- [ ] **5. Switch it on (in every new terminal).**

  ```bash
  source .venv/bin/activate
  ```

  This is `ADDLIBLE` for the session: until you run it, `python` and `pip` use the system's libraries, and the prompt shows `(.venv)` once it's on.

- [ ] **6. Install the libraries, then the project itself.**

  ```bash
  pip install -r requirements.txt
  ```

  ```bash
  pip install -e .
  ```

  The first installs everything the project depends on, like the add-ins an Alteryx workflow needs; the second makes `rag_lab` importable, with your edits taking effect straight away.

- [ ] **7. Run all the tests once, then the ones that must pass.**

  ```bash
  pytest
  ```

  ```bash
  pytest tests/test_download.py tests/test_smoke.py
  ```

  The first is a baseline run, with many expected `NotImplementedError` failures from the stubs; the second must show **all passed**, proving the setup is right, like a test run before you change a program.

- [ ] **8. Run the download step, then read the text it wrote.**

  ```bash
  python -m rag_lab.download
  ```

  Like a nightly job that receives a file and converts it, it saves the BCBS 239 PDF to `data/raw/` and writes `data/processed/bcbs239.txt`; open that file and read a few pages, because every later step works on it (keep it local: it's git-ignored, and the BIS allows only limited extracts).

---

## Part 2: implement `chunker.py` first

- [ ] **9. Make a branch for the work.**

  ```bash
  git switch -c chunker
  ```

  It keeps the change separate until it works, like developing in a test library before promoting.

- [ ] **10. Read the spec before writing code.** Read the docstring in `src/rag_lab/chunker.py`, the comments in `tests/test_chunker.py`, and the chunking part of `docs/chunking_embeddings.md`; work the `"abcdefghij"`, size 4, overlap 2 example on paper.

  The docstring is the program specification and each test comment is one line of the test plan.

- [ ] **11. Run only the chunker's tests while you work.**

  ```bash
  pytest tests/test_chunker.py
  ```

  Fast feedback on one module, like compiling and testing one program; follow the guide's order (the `ValueError` checks, empty text, the main loop, the edges), and use `-k rejects` to run tests by name.

- [ ] **12. Check "done".**

  ```bash
  pytest tests/test_chunker.py -v
  ```

  **Done = 13 passed, 0 failed**, and no `NotImplementedError` left in `chunker.py`; then try `chunk_text` on `bcbs239.txt` in a notebook and look at a few chunks, like a Browse tool after the step.

- [ ] **13. Commit, push, and merge.**

  ```bash
  git add src/rag_lab/chunker.py
  ```

  ```bash
  git commit -m "Implement chunk_text"
  ```

  ```bash
  git push -u origin chunker
  ```

  Then open a pull request on GitHub and merge it: like promoting the object to production with a change record (clear any notebook outputs before committing, as ROADMAP step 2 says).

---

## Part 3: then `embedder.py`

- [ ] **14. Start a fresh branch from the updated main.**

  ```bash
  git switch main
  ```

  ```bash
  git pull
  ```

  ```bash
  git switch -c embedder
  ```

  It picks up the merged chunker first, like refreshing your test library from production.

- [ ] **15. Implement with the fake model first.**

  ```bash
  pytest tests/test_embedder.py
  ```

  These tests pass a tiny fake `embed_fn`, so nothing is downloaded or installed yet, like testing against a stub of the program you call; do the empty list, order, one call with the whole list, then plain floats.

- [ ] **16. Check "done".**

  ```bash
  pytest tests/test_embedder.py -v
  ```

  **Done = 8 passed, 0 failed.** One import test passes already; keep it passing by importing `sentence_transformers` *inside* the function, and note that the default-model test uses a fake library, so it passes without the real one.

- [ ] **17. Then the real model.** Uncomment `sentence-transformers` in `requirements.txt`, then:

  ```bash
  pip install -r requirements.txt
  ```

  It's a big install that brings in PyTorch, and the first real use downloads `all-MiniLM-L6-v2`, like installing a large product once; check that a few chunks of BCBS 239 give 384 numbers each in a notebook, rerun `pytest tests/test_embedder.py`, then commit, push and merge as in step 13.

---

## After that

Next is the retriever (ROADMAP step 5, which needs `chromadb` uncommented). Once it works, `tests/test_pipeline.py` stops being skipped and becomes your progress meter for the whole project ([pipeline.md](pipeline.md)).
