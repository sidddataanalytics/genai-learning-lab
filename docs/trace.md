# Tracing: seeing what a run did, and how long each step took

A RAG answer is several steps: search the documents, call the model, perhaps use a tool, call the model again. An agent chooses its own steps. When an answer is **wrong** or **slow**, the final text alone can't tell you why. A **trace** is the record of every step of one run.

Everything is in one file, with no logic yet. Each function only says `raise NotImplementedError`:

- `src/rag_lab/trace.py`: `start_trace`, `add_step`, `summarise_trace` and `format_trace`.

You write the code. `tests/test_trace.py` tells you when it's right. Nothing here calls a model, times anything, or needs an API key.

---

## The idea

| | |
|---|---|
| **Plain meaning** | One dictionary per run: its name (usually the question) and a list of steps. Each step has a **kind** (`retrieve`, `model`, `tool` or `other`), a short **detail**, and the **seconds** it took. |
| **AS400 analogy** | **A job log** (`DSPJOBLOG`). Every command the job ran is listed in order, with its messages. After a failure you read down the log to find the step that went wrong. A trace is a job log for one question. |
| **Alteryx analogy** | **The Results window's messages** after a run: each tool reports what it did and how long it took, and you scan the times to find the tool that makes the workflow slow. |

```
start_trace      ->  a new, empty trace for one run
add_step         ->  one step appended: kind, detail, seconds
summarise_trace  ->  total time, steps per kind, the slowest step
format_trace     ->  the trace as readable lines
```

A made-up example, formatted:

```
How quickly must risk data be available in a crisis?
1. [retrieve] search bcbs239, k=3 (0.12 s)
2. [model] answer prompt (1.75 s)
3. [tool] calculator 5 / 14 (0.01 s)
4. [model] final answer (1.75 s)
```

### Why you need to see this

- **Wrong answers.** Did search return the wrong passage, or did the model misread the right one? The trace shows what each step got, so you fix the right part.
- **Slow answers.** Is the time in search, the model or a tool? You can only speed up what you can see. Usually it's the model calls.
- **Agents.** The model chooses its own steps. Without a trace you can't tell that it searched three times, or that a tool failed and it quietly tried again.
- **Cost.** Each `model` step is a paid call. `counts["model"]` per run, together with [usage_log.md](usage_log.md), shows where the money goes.

It's the same habit as reading the job log after an overnight batch run, rather than only checking whether the final report appeared.

### Why the kinds are fixed

`add_step` accepts only four kinds and refuses anything else, even `"Model"` with a capital letter. If any spelling were allowed, the counts would split one kind across several names (`model`, `Model`, `llm`) and every summary would be wrong. It's like a fixed set of message types in a job log: a report reading the log can rely on them.

### Who measures the seconds?

Not this module. It records the number it's given. In real use, you'd time a step with the standard library:

```python
import time

start = time.perf_counter()
# ... the step ...
seconds = time.perf_counter() - start
```

Keeping the timing out means the tests can pass exact, made-up times, such as 1.75, and know the exact result.

---

## Running the tests

```bash
pytest tests/test_trace.py
```

Right now all 22 tests fail with `NotImplementedError: TODO: learner implements this`. That's expected. Each test has a comment above it saying what it proves: read those as your requirements.

---

## Recommended order

1. **Read** the module docstring and the four function docstrings in `trace.py`. On paper, add up the four steps in the example above, and pick the slowest. There's a tie: which one wins?
2. **`start_trace`:** make `test_start_trace` and `test_start_trace_rejects_empty_name` pass. (Hint: `.strip()`.)
3. **`add_step`, the happy path:** build the step and append it. Make `test_add_step_appends_one_step`, `test_add_step_keeps_order` and `test_add_step_accepts_each_kind` pass.
4. **`add_step`, the checks:** make `test_add_step_rejects_unknown_kind`, `test_add_step_rejects_negative_seconds` and `test_add_step_leaves_trace_unchanged_on_error` pass. The error message must list the allowed kinds: the module's `KINDS` tuple already holds them. Put the checks before the append.
5. **`summarise_trace`, total and counts:** make `test_summarise_total_seconds`, `test_summarise_rounds_total` and `test_summarise_counts` pass. (Hint: `counts.get(kind, 0) + 1`.)
6. **`summarise_trace`, slowest and empty:** make `test_summarise_slowest_first_on_tie` and `test_summarise_no_steps` pass. Think about `>` versus `>=` when comparing seconds: one keeps the first of a tie, the other the last. Return the step's own dictionary, not a copy.
7. **`format_trace`:** make the three `test_format_trace_...` tests pass. (Hints: `enumerate(steps, start=1)`, `f"{seconds:.2f}"`, and `"\n".join(lines)`.)
8. **Try it in a notebook:** start a trace, time two small steps of your own with `time.perf_counter()` (for example, `sum(range(1_000_000))`), add them, and print `format_trace` and `summarise_trace`.

Ask for a review after steps 4 and 6.

---

## Later: tracing real runs

Once the answer step and the agent call a real model, call `add_step` around each search, model call and tool call, and print `format_trace` when an answer looks wrong. Dedicated tracing tools do the same at a larger scale, with a web page per run. The idea is this module: an ordered list of steps with kinds and times.

Be careful what goes into `detail` if you save traces to a file. Keep it short, such as `"search bcbs239, k=3"`, and leave out document text, keys or anything personal.
