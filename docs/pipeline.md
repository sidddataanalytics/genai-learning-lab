# The pipeline and its acceptance test: the real finish line

Each module in this project has its own tests: the chunker's tests check the chunker, the retriever's tests check the retriever, and so on. Those are **unit tests**. They test one part at a time, often with the other parts replaced by fakes.

This step adds two things:

- `src/rag_lab/pipeline.py`: two functions, with no logic yet, that join the existing steps into the whole RAG flow:
  - **`build_knowledge_base`**: texts → `chunk_text` → `build_index` → the number of chunks stored.
  - **`ask`**: question → `search` → `answer_question` → the answer with its sources.
- `tests/test_pipeline.py`: an **acceptance test** that runs the whole flow, end to end, with the *real* chunker, embedder, retriever and answer step.

---

## Why the end-to-end test is the real finish line

Every unit test can pass while the project still doesn't work. Each part can be right on its own and wrong in how it connects to the next. Here are two ways that can happen:

- The retriever stores chunks in collection "docs", but `ask` searches collection "e2e".
- The answer step numbers passages from 1, but something earlier hands it the wrong list.

The unit tests can't see these mistakes, because each one replaces its neighbours with fakes. The acceptance test replaces only the two things that would need a real model (`embed_fn` and `llm`). Everything else is your real code, running together. **When it passes, the project does its job**: documents go in, a question comes out answered, with the passage it came from.

| | |
|---|---|
| **AS400 analogy** | Unit tests are each program's own test run. The acceptance test is the **full job-stream test**: the CL program that runs the whole batch, chunk then embed then store, on a small test library, followed by a check of the final report. A job stream is only accepted when it runs end to end, however good each program is alone. |
| **Alteryx analogy** | Unit tests are testing each macro on its own. The acceptance test is running the **master workflow** on a small sample file and checking the final output with a Test tool. |

### What "green" proves, and what it doesn't

When it passes, it proves:
- chunking, embedding, storing, searching and answering all work **together**;
- the settings (`chunk_size`, `overlap`, `k`, `collection_name`) reach the step that uses them;
- the answer cites a passage, and the "Sources:" list shows that passage.

It **doesn't** prove that answers are *good* with a real model and real documents. The fake embedding only counts a few words, and the fake model always gives the same reply. Measuring real quality is what the evaluation step is for ([evaluate.md](evaluate.md)).

---

## How to use it while implementing the other modules

The acceptance test is a progress meter. Run it after each module you finish:

```bash
pytest tests/test_pipeline.py -v
```

**1. It's skipped at first.** The file starts with `pytest.importorskip("chromadb")`, like the retriever's tests, so it shows `SKIPPED` until `chromadb` is installed. Install it when you start the retriever (uncomment it in `requirements.txt`, as the roadmap says). The same applies on GitHub: the CI check skips this file until `chromadb` is in `requirements.txt`.

**2. Read which stub it stopped at.** When it fails with `NotImplementedError`, the **last** lines of the traceback name the file and function it reached. That's the next thing to implement. In AS400 terms, it's like a job log that shows which step of the job stream ended abnormally.

```
src/rag_lab/chunker.py:45: in chunk_text
    raise NotImplementedError("TODO: learner implements this")
```

**3. Follow it through the modules, one at a time.** The test stops at the first stub it *reaches*, in the order the code calls them: `build_knowledge_base` → `chunk_text` → `build_index` (which calls `embed_texts` inside it) → `search` → `answer_question`. A sensible order, with each module's own tests green before you move on:

| Step | Write | Its own tests | Where the acceptance test stops afterwards |
|---|---|---|---|
| start | (nothing yet) | | `pipeline.build_knowledge_base` |
| 1 | `pipeline.py`: both functions. They're short, and only call the other modules. | none of their own | `chunker.chunk_text` |
| 2 | `chunker.py` | `tests/test_chunker.py` | `retriever.build_index` |
| 3 | `embedder.py` | `tests/test_embedder.py` | still `retriever.build_index`: the embedder is called from inside it. The retriever's own tests need `embed_texts`, which is why it comes first. |
| 4 | `retriever.py` (install `chromadb`) | `tests/test_retriever.py` | `answer.answer_question` |
| 5 | `answer.py` | `tests/test_answer.py` | **passes** |

**4. When a unit test passes but the acceptance test fails,** the problem is in how the parts connect. Check what each function hands to the next one: the arguments, their order, and the collection name. Print the intermediate values in a notebook if needed: the chunks, then the passages search returns, then the prompt.

**5. Keep it green afterwards.** Once it passes, run it after every change you make to any of the modules. If it turns red, the change broke the whole flow, even if that module's own tests still pass.

---

## The two functions, briefly

Both functions are short by design: they only call existing functions in the right order, with the right values. The docstrings name each one. As in `cli.py`, import the other project modules **inside** each function.

- **`build_knowledge_base`** checks for an empty list first, chunks every text, stores all the chunks with **one** call to `build_index`, and returns the count.
- **`ask`** calls `search` once, then returns `answer_question`'s result unchanged. An empty question raises `ValueError` from `search` before the model is ever called.

Neither function prints messages or catches errors. The command line (`cli.py`) is where errors become friendly messages. Later, `cli.run_index` and `cli.run_ask` could call these two functions instead of repeating the steps.
