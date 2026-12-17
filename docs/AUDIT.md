# Independent review of `genai-learning-lab`

Reviewed: 17 December 2026, at commit `e330464` (the tip of `main`).
Scope: every file in the repository and its Git history. Nothing else was changed in this review.

How I checked:

- I read every tracked file and looked through the commit history, including author details and the files each commit changed.
- I followed the README setup steps in a clean copy of the repository (Python 3.13, new virtual environment). Every step worked, and `pytest` ended with **36 failed, 10 passed, 1 skipped**.
- I read the GitHub Actions log of the latest run on `main`. It gave the same 36 / 10 / 1 result.
- I ran `python -m rag_lab.download` for real against `www.bis.org`, using the project's own code and user agent, and read the BIS copyright terms page.

> **Most important finding: the download step no longer works.** The URL in `data_sources.json:4` is now redirected (HTTP 301) to the BIS web page *about* BCBS 239. `requests` follows the redirect, gets an HTML page with status 200, and `download.py` saves it as `data/raw/bcbs239.pdf`. `pdf_to_text` then fails with `PdfStreamError: Stream has ended unexpectedly`. Running the command again prints `skip … (already downloaded)` and fails the same way, because the bad file is trusted. The PDF now lives at `https://www.bis.org/publications/201301-guidelines-principles-effective-risk-data-aggregation-and-risk-reporting.pdf`. With that URL, the same code downloads the file and writes all 28 pages correctly. Details are in 3.11 and 3.12.

Severity labels: **High** = fix before relying on it. **Medium** = will confuse or mislead. **Low** = polish.

---

## 1. Secrets, personal and employer information

**Result: no secrets and no employer information found.** A few low-risk personal items are listed below so you can decide about them yourself.

| # | Finding | Where | Severity |
|---|---|---|---|
| 1.1 | No API keys, tokens or passwords in any file or in any earlier commit. I searched for common key patterns (`sk-`, `ghp_`, `AKIA`, `api_key`, `token`, `password`). `.env.example` has only commented-out names with no values. | `.env.example:2-3` | none |
| 1.2 | `.env`, `.envrc` and `.venv` are git-ignored, so a real key file can't be committed by accident. | `.gitignore:153-155` | none |
| 1.3 | Commit authors use GitHub's private `noreply` address and Anthropic's `noreply` address. No personal email address is in the history. | `git log` | none |
| 1.4 | No employer, client or bank names appear anywhere. The only organisation named is the BIS, as the public publisher of BCBS 239. | — | none |
| 1.5 | The repository **is public** (GitHub reports `visibility: public`). LEARNING.md tells readers about the author's background ("knows RPG on AS400 and drag-and-drop tools like Alteryx"), and the README names the BITS Pilani programme. This is harmless, but it is a personal profile that anyone can read. Keep it only if you're happy with that. | `LEARNING.md:3`, `README.md:3` | Low |
| 1.6 | Commit messages end with `Claude-Session: https://claude.ai/code/session_…` links. Only your account can open them, so they leak nothing, but they are permanently in the public history. | commit bodies | Low |
| 1.7 | **Watch out for notebooks.** `notebooks/` is committed, and Jupyter saves cell *outputs* in the `.ipynb` file. A notebook can easily save BCBS 239 text, model replies, error traces that contain your home-folder path (`/home/<your-user>/…`), or a key printed while debugging. Nothing in the repo prevents that yet. See "Next after the top five" in section 6. | `notebooks/.gitkeep`, `.gitignore:80` (ignores checkpoints only) | Medium |
| 1.8 | `python-dotenv` is installed but never imported, so nothing reads `.env` yet. That's fine for now. When you add the answer step, load the key with `load_dotenv()` and never `print()` it. | `requirements.txt:4` | Low |

---

## 2. Data sources and licence notes

`data_sources.json` lists one source:

| Name | URL | Public? |
|---|---|---|
| `bcbs239` | `https://www.bis.org/publ/bcbs239.pdf` | Yes. BCBS 239 (January 2013) is free on the BIS website with no login. **But this URL is out of date**: it now redirects to an HTML page. The PDF is at `https://www.bis.org/publications/201301-guidelines-principles-effective-risk-data-aggregation-and-risk-reporting.pdf` (checked: 28 pages, `application/pdf`). |

**The `licence_note` is accurate as far as it goes.** The PDF itself says "Brief excerpts may be reproduced or translated provided the source is cited", and the note at `data_sources.json:5` says that. The PDF and the text made from it are git-ignored (`.gitignore:226-228`), so the document itself isn't redistributed.

**What the BIS terms actually say** (BIS website, "Terms and conditions", section "Copyright and permissions", read for this review). Without asking for permission, you may:

- download, display, print, copy or redistribute BIS material **for non-commercial purposes**;
- reproduce a **"limited extract"** in other publications or products, free of charge, **provided the BIS is cited as the source**. A limited extract means **at most 400 words of text, or two tables or graphs, and never more than 10% of the publication**.

The terms also say that links to the BIS website must not imply endorsement by, or affiliation with, the BIS. Anything beyond these limits needs written permission from the BIS.

The current note's "brief excerpts" is vaguer than the real rule. Writing the 400-word / 10% limit into the note makes it something you can check.

**What still needs doing before you share this more widely:**

| # | Needed | Why | Where |
|---|---|---|---|
| 2.1 | **Choose a licence for your own code** (for example MIT) and add a `LICENSE` file. | The repo is public, but GitHub reports `license: null`. Without a licence, other people may read the code but have no legal right to reuse it. This is ROADMAP item 13. | repo root, `docs/ROADMAP.md:26` |
| 2.2 | **Record where the terms come from.** Add a `terms_url` (`https://www.bis.org/about/terms-conditions#copyright-and-permissions`) and a `retrieved` date to each entry, and write the real limit into the note: "non-commercial use; extracts of up to 400 words, never over 10%, citing the BIS". | A note in your own words can't be checked later. The terms can change, and the date shows which version you relied on. | `data_sources.json:5`, `README.md:130-138` |
| 2.3 | **Only limited extracts in anything you publish.** The finished app will show source passages, which is fine. But a committed notebook output, a screenshot or a demo that prints whole pages can go past 400 words. Always name the source ("BCBS 239, BIS, 2013, p. N") next to an extract, and don't word a README or demo so that it suggests the BIS endorses the project. | The BIS permission covers extracts of up to 400 words and no more than 10%, with the BIS cited. | README "Limitations", future answer step |
| 2.4 | **Keep derived data local.** `data/chroma/` holds the full text of every chunk alongside its vectors. It is already ignored (`.gitignore:228`). Keep it that way, and don't upload it anywhere else, such as a hosted vector database or a Hugging Face dataset. | It is effectively a full copy of the document. | `.gitignore:228`, `src/rag_lab/retriever.py:33` |
| 2.5 | **Note the model's licence when you add it.** `all-MiniLM-L6-v2` (sentence-transformers) is published under Apache 2.0. Add a line to the README when the embedder starts using it. | You'll be redistributing nothing, but users should know what they download. | `src/rag_lab/embedder.py:26`, `requirements.txt:10` |
| 2.6 | **Wikipedia isn't "anything goes".** The README suggests Wikipedia as an example of a public source. Wikipedia text is under CC BY-SA, which requires attribution and that shared adaptations use the same licence. A `licence_note` for Wikipedia should say that. | "Public" is not the same as "free to reuse". | `README.md:120` |
| 2.7 | `download.py` sends `User-Agent: rag-lab-learning-project`. The BIS accepted it for both the redirected URL and the new PDF URL, so the user agent is **not** the problem. | — | `src/rag_lab/download.py:73` |

---

## 3. Do the README setup steps work exactly as written?

I followed `README.md:72-112` in a fresh copy. **On a machine that already has Python with `venv`, every command works.** These are the mismatches between the text and what a new reader on WSL 2 Ubuntu will actually hit:

| # | Step | What the README says | What actually happens | Severity |
|---|---|---|---|---|
| 3.1 | Before step 1 | "Run these from the project folder." (`README.md:74`) | There's no step that *gets* the project folder: no `git clone https://github.com/sidddataanalytics/genai-learning-lab.git` and no `cd genai-learning-lab`. A new reader doesn't know where "the project folder" is. | Medium |
| 3.2 | Step 1 | `python3 -m venv .venv` (`README.md:79`) | On a fresh WSL 2 Ubuntu install this **fails**: Ubuntu ships Python without the `venv` module and prints "ensurepip is not available". The fix is `sudo apt update && sudo apt install python3-venv python3-pip`. Neither the README nor LEARNING.md mentions it. | **High** |
| 3.3 | Step 1 | (nothing about versions) | `pyproject.toml:5` needs Python **3.10 or newer**. Ubuntu 22.04 has 3.10 and 24.04 has 3.12, so both are fine, but the README should say so and show `python3 --version`. | Low |
| 3.4 | Step 2 | `source .venv/bin/activate` | Works. It would help to say that the prompt then starts with `(.venv)`, so the reader can see it worked, and that `deactivate` switches it off. | Low |
| 3.5 | Step 3 | `pip install -r requirements.txt` | Works, but `jupyterlab` (`requirements.txt:3`) pulls in about 100 packages, so this is a slow first step for a "check it works" setup. Fine, but worth a "this takes a few minutes" note. | Low |
| 3.6 | Step 5 | "The download and smoke tests pass." (`README.md:106`) | Accurate but incomplete. **Four** files have passing tests: all 7 download tests, the smoke test, `test_module_imports_without_sentence_transformers` and `test_tools_describes_both_tools`. A beginner sees a wall of red and can't tell whether it's the *expected* red. State the exact last line to expect: `36 failed, 10 passed, 1 skipped`. | Medium |
| 3.7 | Step 5 | "`tests/test_retriever.py` is skipped" | Correct: it shows as the `1 skipped`. Saying "1 skipped (that's the retriever file)" would join the two facts. | Low |
| 3.8 | Steps 4-5 | Step 4 says `pip install -e .` makes the package importable, and LEARNING.md says the `src/` layout "forces you to install" it. | `pyproject.toml:16` sets `pythonpath = ["src"]` for pytest. So `pytest` works **even without step 4**, and only `python -m rag_lab.download` and notebooks need it. Nothing breaks, but the explanation in LEARNING.md (see 4.3) is wrong. | Low |
| 3.9 | Step 6 | `jupyter lab` | In WSL, a browser often doesn't open by itself. The terminal prints a `http://localhost:8888/lab?token=…` link. Say "Ctrl+click the link it prints" and "press Ctrl+C twice to stop it". | Low |
| 3.10 | Data | `python -m rag_lab.download` (`README.md:125`) | Must be run from the project folder: the paths in `download.py:21-23` are relative to wherever you run it. Run it from `notebooks/` and it fails with `FileNotFoundError: data_sources.json`. The Setup section says this once (`README.md:74`), but the Data section is further down and doesn't repeat it. | Medium |
| 3.11 | Data | `python -m rag_lab.download` "downloads them and turns each PDF into text" (`README.md:122-128`) | **It fails today.** Run live, it printed `saved  data/raw/bcbs239.pdf`, then `invalid pdf header: b'\n<!DO'` and a `PdfStreamError` traceback. The saved "PDF" is the 135 KB HTML page titled "Principles for effective risk data aggregation and risk reporting". Cause: the URL in `data_sources.json:4` is redirected (301) to `https://www.bis.org/publications/201301-guidelines-principles-effective-risk-data-aggregation-and-risk-reporting`, and `requests.get` follows redirects silently. **Fix:** change the `url` to the `.pdf` address in section 2. I checked that it works with the current code. The output file name changes to that long name, but the `.txt` still uses `name` (`bcbs239`). | **High** (`data_sources.json:4`) |
| 3.12 | Data | "A file that's already in `data/raw/` isn't downloaded again." (`README.md:128`) | True, and in this case that makes things worse. After 3.11, every re-run prints `skip … (already downloaded)` and fails in the same way, so the program never recovers by itself. The reader has to know to delete `data/raw/bcbs239.pdf`. Two small code guards would have caught it, and would catch the next time a site does this: check that the reply's `Content-Type` is `application/pdf`, or that `response.content` starts with `%PDF`, **before** saving (`download.py:75-82`). None of the tests catch this, by design, because they never use the network (`tests/test_download.py:71-75` only checks the JSON's shape). | **High** (`download.py:64-82`) |

---

## 4. Gaps and confusing parts for a reader new to Python

The guides are strong: every concept has a plain meaning plus an AS400 and an Alteryx analogy, the tests have "Proves …" comments, and each guide has a step-by-step order. The problems are a few **out-of-date statements** and some **Python features the stubs need but no guide teaches**.

### 4a. Statements that are now wrong

| # | Where | Says | Reality |
|---|---|---|---|
| 4.1 | `LEARNING.md:45` | Each step will become "`load.py`, `chunk.py`, `embed.py` and `retrieve.py`" | The files are `download.py`, `chunker.py`, `embedder.py`, `retriever.py`, plus `tools.py` and `agent.py`. A reader looking for `chunk.py` won't find it. |
| 4.2 | `LEARNING.md:59` | "There's one test so far, `test_smoke.py`." | There are seven test files: 46 tests run today, plus 10 more in `test_retriever.py`, which is skipped. |
| 4.3 | `LEARNING.md:47` | The `src/` layout "forces you to *install* the package … Your tests … then use the code the same way any other program would" | `pyproject.toml:16` (`pythonpath = ["src"]`) lets pytest find the code without installing it, so the tests do *not* prove the install works. Either drop that setting or reword the paragraph. |
| 4.4 | `docs/retrieval.md:112` | "That guide and `embedder.py` arrive with the chunking and embedding pull request; merge that one before this." | Already merged. The sentence reads as an instruction to do something that can't be done. |
| 4.5 | `LEARNING.md:96` | "So far two are switched on" | Correct for the *RAG* libraries only. `pytest`, `jupyterlab` and `python-dotenv` are also switched on. Say "two of the RAG libraries". |
| 4.6 | `README.md:54-70` | Folder layout | Doesn't list `LEARNING.md` itself, or `data/chroma/`, which appears once the retriever runs. |

### 4b. Python the stubs need but no guide explains

Each item below is used in the tests or required by a docstring. A reader who knows RPG but not Python will get stuck on it:

| # | Concept | Needed for | First appears |
|---|---|---|---|
| 4.7 | **Exceptions: `raise`, `try` / `except`, catching one error and raising another** | `chunk_text` ValueErrors; agent rule "a tool that raises doesn't crash"; retriever "catch Chroma's error and raise `LookupError`" | `src/rag_lab/agent.py:54-57`, `src/rag_lab/retriever.py:91-93`. `docs/retrieval.md:79` gives an RPG analogy (`%FOUND`) but never shows `try:`/`except:`. The `MONITOR`/`ON-ERROR` analogy in `docs/agent.md:92` is excellent; reuse it with a 4-line Python example. |
| 4.8 | **`lambda`** | `docs/agent.md:134` and `agent.py:23` (`lambda q: search_documents(q, search)`); every `test_tools.py` search test | Never explained. One sentence ("a one-line function without a name") would do. |
| 4.9 | **Type hints** (`text: str`, `-> list[str]`) | Every stub signature | Never explained. Say they are labels for the reader, and that Python does not check them, unlike RPG's `LIKE`/`DCL-S`. |
| 4.10 | **`@pytest.mark.parametrize`, fixtures, `tmp_path`, `monkeypatch`** | `tests/test_chunker.py:57`, `tests/test_tools.py:14`, `tests/test_retriever.py:25` | `tmp_path` and `monkeypatch` are explained in `LEARNING.md:142` and `docs/retrieval.md:88`. `parametrize` (one test run once per row of inputs, which is why the two calculator tests show as 12 failures) is not. |
| 4.11 | **How to read a pytest failure** | Every guide says "turn each failure into a pass" | None of them shows what a failure looks like (`E` lines, `assert … == …` diffs) or how to run one test (`pytest tests/test_chunker.py::test_zero_overlap`) or stop at the first failure (`pytest -x`). |
| 4.12 | **Classes** | `ScriptedLLM` in `tests/test_agent.py:16` | The agent guide explains *what* it does (`docs/agent.md:99`) but not what `class`, `__init__`, `self` or `__call__` mean. You don't need to write one, but reading the test is part of the brief. |
| 4.13 | **Slicing and `range` with a step** | The chunker's main loop | `docs/chunking_embeddings.md` gives the rule ("starts `chunk_size - overlap` later") but never shows `text[start:end]` or `range(0, len(text), step)`. These are the two tools the solution needs; a hint (not the answer) would match the style of `tools.py:48`. |

### 4c. Smaller confusing points

| # | Where | Point |
|---|---|---|
| 4.14 | `docs/retrieval.md:50-54` | The worked table lists `aaaa`, `bbbb` and `aab` but not `cccc` = [0, 0, 4], and the next sentence relies on `cccc`. Add the row. (The ranking it claims is correct: cosine 0.89, 0.45, 0.) |
| 4.15 | `src/rag_lab/agent.py:32-46` | The contract doesn't say what to do if the model returns something that is neither `"tool"` nor `"final"`, or leaves out `"name"`. Real models do this. Either add a rule ("treat it as an error message to the model") or say it's out of scope. |
| 4.16 | `src/rag_lab/retriever.py:60-62`, `docs/retrieval.md:91-93` | `chromadb` is unpinned (`requirements.txt:11`). Its API for the cosine setting and its "collection not found" error type have changed between releases. Tell the reader to pin the version they install (for example `chromadb==<version you got>`) so the guide's hints and their code stay in step. |
| 4.17 | `docs/chunking_embeddings.md:23` | "all 30 pages of BCBS 239". The current PDF has **28** pages (checked). That's a small point, but the guide's whole message is "check the source". |
| 4.18 | `README.md:3` vs `docs/agent.md:3` | The README calls the agent "optional" and the final answer step "not started". The agent guide opens as though the RAG answer step already exists ("you always search, then you always ask the LLM"). One clause ("once the answer step exists") avoids the confusion. |

---

## 5. Does the GitHub Actions workflow work as written?

File: `.github/workflows/tests.yml`.

**Yes, it runs correctly.** The last run on `main` installed everything and ran all tests, with the same 36 failed / 10 passed / 1 skipped as a local run. The header comment (`tests.yml:3-9`) correctly warns that it will fail until the stubs are done. Points to fix:

| # | Finding | Where | Severity |
|---|---|---|---|
| 5.1 | **The check is always red, so it can't warn you about a real break.** If a change broke `download.py`, the run would still say "failed", exactly as it does today. You would have to open the log and read every test line to notice. A check that's always red quickly gets ignored. | `tests.yml:39-40` | **High** |
| 5.2 | **Old action versions.** The run log warns: *"Node.js 20 is deprecated … actions/checkout@v4, actions/setup-python@v5 … being forced to run on Node.js 24."* It still works today, but move to the current majors (`actions/checkout@v5`, `actions/setup-python@v6`). | `tests.yml:25`, `tests.yml:28` | Medium |
| 5.3 | **Every pull request runs twice**: once for `push` to the branch and once for `pull_request`. The recent runs show exactly this for `claude/public-polish-…`. Limit `push` to `branches: [main]`. | `tests.yml:13-15` | Low |
| 5.4 | CI tests only Python 3.12, but `pyproject.toml:5` promises 3.10+. Ubuntu 22.04 users get 3.10. Add a small matrix (`["3.10", "3.12"]`) or raise `requires-python`. | `tests.yml:30`, `pyproject.toml:5` | Low |
| 5.5 | CI installs `jupyterlab`, which no test needs, so every run downloads it. A separate `requirements-dev.txt`, or installing only `pytest requests pypdf`, would make runs faster. | `tests.yml:36`, `requirements.txt:3` | Low |
| 5.6 | No `timeout-minutes` on the job (the default is 6 hours). Once real downloads or models get into tests, a hung run can burn minutes. Add `timeout-minutes: 10`. | `tests.yml:21-22` | Low |
| 5.7 | Good practice already in place: `permissions: contents: read` (`tests.yml:17-18`), pip caching (`tests.yml:31`), and **no network in tests** (all downloads are faked). | — | none |

---

## 6. The five most valuable improvements, ranked

1. **Fix the download, and make it fail safely** (fixes 3.11 and 3.12). Change `url` in `data_sources.json:4` to `https://www.bis.org/publications/201301-guidelines-principles-effective-risk-data-aggregation-and-risk-reporting.pdf`. In `download.py`, refuse to save a reply that doesn't start with `%PDF` when the URL ends in `.pdf`, and say so clearly ("got a web page, not a PDF: check the URL"). Add one test for that with a `FakeResponse` whose content is `b"<!DOCTYPE html>"`. *Why first:* it's the only step that's meant to work, it's broken today, and the fix is one line of JSON plus about three lines of code. The guard is also good practice to learn, because publishers move files all the time.

2. **Make CI tell you something** (fixes 5.1 and 5.2). Split the workflow into two jobs. A **"working code"** job runs `pytest tests/test_download.py tests/test_smoke.py` and must pass. A **"learner progress"** job runs the full suite with `continue-on-error: true`, so its red is expected and doesn't hide the first job's result. At the same time, update the actions to `checkout@v5` / `setup-python@v6` and limit `push` to `main`. *Why:* it's the only automatic guard on the one module that works, and today it can't go green.

3. **Make the README setup work on a fresh WSL 2 Ubuntu** (fixes 3.1, 3.2, 3.6, 3.10). Add a "Before you start" block: `sudo apt install python3-venv python3-pip git`, `python3 --version` (needs 3.10+), `git clone …` and `cd genai-learning-lab`. After step 5, state the exact line to expect, `36 failed, 10 passed, 1 skipped`, and which 10 pass. Repeat "from the project folder" next to the download command. *Why:* step 1 currently fails on a clean machine, and that's the first thing a reader tries.

4. **Add a short "Python you'll need" page** (fixes 4.7-4.13). One page, same table style as LEARNING.md: exceptions and `try`/`except` (with the `MONITOR` analogy), `lambda`, type hints, slicing and `range(start, stop, step)`, `parametrize`, classes in one paragraph, and "how to read a pytest failure" with `-x` and `::test_name`. Link to it from each guide's "Recommended order". *Why:* every stub needs at least one of these, and none of the guides teaches them.

5. **Correct the out-of-date statements** (fixes 4.1-4.6, 4.14). That's five lines across `LEARNING.md` and `docs/retrieval.md`, plus the missing `cccc` row. *Why:* small effort, and for someone learning, a guide that contradicts the code costs more trust than a gap does.

**Next after the top five: get the repo ready for sharing** (fixes 2.1, 2.2, 2.3, 1.7). Add a `LICENSE` file. Add `terms_url` and `retrieved` fields to `data_sources.json` (and to `REQUIRED_KEYS` in `download.py:26` if you want them enforced). Use `nbstripout` (or "Clear all outputs before committing" as a written rule) so notebook outputs never carry document text, paths or keys into Git. *Why:* the repo is already public, so these protect you and anyone who reuses it.

Also worth doing, not in the top five: pin the RAG libraries when you switch them on (4.16), add a rule for malformed model replies (4.15), and add `timeout-minutes` to CI (5.6).
