# The answer step: from passages to an answer with sources

Retrieval finds the passages most like the question. The **answer step** is the last part of RAG: it hands the question and those passages to a language model, gets an answer back, and attaches the passages the answer relied on.

```
question + passages  ->  build_prompt   ->  prompt text
prompt text          ->  llm            ->  "Risk data must be accurate [2]."
answer text          ->  format_answer  ->  answer + "Sources:" list
```

Everything for this step is in one file, with no logic yet. Each function only says `raise NotImplementedError`:

- `src/rag_lab/answer.py`: `build_prompt`, `format_answer`, and `answer_question`, which joins them.

You write the code. `tests/test_answer.py` tells you when it's right.

---

## The three functions

### 1. `build_prompt`: write the instructions

| | |
|---|---|
| **Plain meaning** | Build one block of text for the model: the rules ("answer only from these passages"), the numbered passages, and the question. |
| **AS400 analogy** | Building a parameter data structure before a `CALL`: you fill in each field in an agreed layout, so the called program can't misread it. Refusing an empty question works like `VALIDATE` on a screen field: stop bad input before it goes any further. |
| **Alteryx analogy** | A Formula tool that joins fields into one long string: `"[" + ToString([RecordID]) + "] " + [Passage]`, then a Summarize tool that concatenates the rows. |

The passages are numbered `[1]`, `[2]` and so on, so the model can **cite** them: it writes `[2]` beside a claim to say "this came from passage 2". The prompt also tells the model what to say when the passages don't hold the answer, `not found in the sources`, instead of making something up.

When retrieval finds nothing, the prompt says so in plain words ("no source text"). Otherwise the model sees a question and no sources, and might answer from memory.

### 2. `format_answer`: attach the sources

| | |
|---|---|
| **Plain meaning** | Find each `[n]` in the model's reply, look up passage *n*, and add a `Sources:` list underneath. |
| **AS400 analogy** | A report with a footnote section. For each reference number in the detail lines, `CHAIN` to the reference file by key and print the matching record at the bottom. A key with no record (`%FOUND` is off) is skipped, not printed as blank. |
| **Alteryx analogy** | A RegEx tool (Tokenize mode) pulls every `[n]` out of the answer. A Unique tool drops repeats. A Join on passage number keeps matches only, so numbers that don't exist fall out of the **L** (unmatched) side. A Sort by number restores the original order. |

The rules, with an example of each, using three passages:

| Answer says | Sources listed | Rule |
|---|---|---|
| `... [2].` | `[2]` | Only cited passages are listed. |
| `See [3], then [1], and [3] again.` | `[1]`, then `[3]` | Original passage order, each listed once. |
| `Claims [0], [2] and [9].` | `[2]` | `[0]` and `[9]` don't exist, so they are ignored. |
| `not found in the sources` | `Sources: none cited` | Nothing cited, so say so. |

Why ignore numbers that don't exist? Models sometimes cite a passage that was never there. Printing an empty or wrong source would make the answer look more trustworthy than it is.

### 3. `answer_question`: join them

`answer_question` calls `build_prompt`, calls `llm` once with the result, and passes the reply to `format_answer`. It holds no rules of its own. It's like a CL program that only calls three programs in order.

---

## Why the model is passed in as a function

`answer_question` doesn't know which language model it talks to. It receives `llm`, any function that takes a prompt string and returns text. This is called **dependency injection**: the caller hands in the part that talks to the outside world.

- **AS400 picture:** a program that calls a procedure through a procedure pointer rather than a fixed name. In test, the pointer goes to a stub that returns fixed values. In production, it goes to the real service program. The calling program doesn't change.
- **Alteryx picture:** a macro input. The workflow inside is the same whether you feed it a Text Input of sample rows or the live database.

In practice this gives you three things:

1. **Tests with no model.** The tests pass `FakeLLM`, which returns one prepared reply and records the prompt it was given. There's no network, no account, no API key and no cost, and the result is the same on every run.
2. **You can switch models later.** A hosted model, a local model or a fake: each is a few lines wrapped in a function. `answer.py` stays the same.
3. **The tests check your rules, not the model.** If `format_answer` lists the wrong passage, a test fails, whatever the model says.

`run_agent` in [agent.md](agent.md) works the same way, and so does `embed_fn` in the retriever.

---

## Why showing sources matters for banking documents

The documents in this project are public banking-regulation texts such as BCBS 239. In that setting, an answer without a source is of little use:

- **Anyone can check it.** A reader opens passage `[2]` and confirms it says what the answer claims. A language model can misread a passage, or state something the passage doesn't contain. The source list is how you catch that.
- **It leaves an audit trail.** In regulated work, a statement about a requirement is expected to point to the clause it comes from. That's the same habit as tracing a report figure back to its source table: data lineage, which is what BCBS 239 itself asks for.
- **"Not found" is a useful answer.** "Not found in the sources" tells the reader to look elsewhere. A confident answer with nothing behind it can lead to a wrong decision.
- **It shows retrieval problems.** If answers keep citing the wrong passage, or say "not found" when the answer is in the document, the problem is usually chunking or retrieval, not the model. Sources make that visible.

A source list shows where an answer came from. It doesn't prove the answer is right. Read the passage before relying on the answer.

---

## Running the tests

```bash
pytest tests/test_answer.py
```

Right now all 14 tests fail with `NotImplementedError: TODO: learner implements this`. That's expected. Each test has a comment above it saying what it proves: read those as your requirements.

---

## Recommended order

**Python you'll need** (from [PYTHON_BASICS.md](PYTHON_BASICS.md)): [exceptions](PYTHON_BASICS.md#exceptions-raise-try--except) for the empty-question `ValueError`, [reading a small class](PYTHON_BASICS.md#reading-a-small-class-in-a-test) for `FakeLLM` in the tests, [`lambda`](PYTHON_BASICS.md#lambda-a-one-line-function-with-no-name) for the fake `llm` in step 8, [pytest tools](PYTHON_BASICS.md#pytest-tools-parametrize-fixtures-tmp_path-monkeypatch) for `parametrize` and `pytest.raises`, and [how to read a pytest failure](PYTHON_BASICS.md#how-to-read-a-pytest-failure).

1. **Read** the docstrings in `answer.py`, and on paper, write the prompt you would want for one question and the three test passages.
2. **`build_prompt`, the guard:** raise `ValueError` for an empty or spaces-only question. Make `test_prompt_rejects_empty_question` pass. (Hint: `.strip()`.)
3. **`build_prompt`, the numbering:** number the passages, one per line, and include the question. Make `test_prompt_numbers_passages_in_order` and `test_prompt_contains_question` pass. (Hint: `enumerate(passages, start=1)`.)
4. **`build_prompt`, the instructions:** add the "answer only from the passages" rule and the exact words `not found in the sources`, then the empty-passages case. Make the remaining two prompt tests pass.
5. **`format_answer`, the simplest case:** one citation, exact layout. Make `test_format_lists_cited_passage` pass. (Hint: the `re` module's `findall` can find every `[n]`.)
6. **`format_answer`, the rules:** only cited passages, original order, no repeats, ignore numbers that don't exist, and `Sources: none cited`. Make the other four format tests pass. Go one test at a time. (Hint: a `set` holds each number once.)
7. **`answer_question`:** three lines that join the other two. Make the last three tests pass.
8. **Try it in a notebook** with a small fake `llm` of your own, for example `lambda prompt: "Risk data must be accurate [2]."`, and passages from the retriever's `search`.

Ask for a review after steps 4 and 6. Connecting a real model comes later and will need an API key in `.env`, or a local model. Nothing in this step calls one.
