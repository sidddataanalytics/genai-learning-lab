# Usage log: tracking language-model calls and their cost

Every call to a hosted language model is charged by the **token**, a piece of a word (roughly 3 to 4 characters of English). The model reads your prompt (**input tokens**) and writes its reply (**output tokens**), and the two usually have different prices. A RAG answer is several calls: embedding the question, the answer itself, and, with an agent, a few more. Small costs add up quietly.

This step builds a **usage log**: one record per call, and the sums a budget holder asks for.

Everything is in one file, with no logic yet. Each function only says `raise NotImplementedError`:

- `src/rag_lab/usage_log.py`: `record_call`, `cost_of`, `total_by` and `check_budget`.

You write the code. `tests/test_usage_log.py` tells you when it's right. Nothing here calls a model or needs an API key.

---

## The idea

| | |
|---|---|
| **Plain meaning** | A list of records, one per model call: the day, the task, the model, and the token counts. From that list you work out each call's cost, totals per day, task or model, and whether you're within budget. |
| **AS400 analogy** | **Job accounting.** With `QACGJRN` on, the system writes a journal entry for every job, with its CPU and I/O use, and month-end reports charge each department back. Each record here is one journal entry, and `total_by` is the month-end summary. |
| **Alteryx analogy** | **A usage ledger.** Each call appends a row (Output Data, append mode). A Formula tool prices each row, a Summarize tool groups and sums, and a Filter flags anything over budget. |

```
each model call  ->  record_call   ->  one record appended to the log
one record       ->  cost_of       ->  its cost
the whole log    ->  total_by      ->  cost per day, task or model
the whole log    ->  check_budget  ->  spent, remaining, over budget?
```

A record looks like this:

```python
{"day": "2026-12-01", "task": "answer", "model": "example-small",
 "input_tokens": 1000, "output_tokens": 200}
```

### The cost formula

Prices are quoted **per million tokens**, separately for input and output:

```
cost = input_tokens  × input price  ÷ 1,000,000
     + output_tokens × output price ÷ 1,000,000
```

With the **made-up example** prices used in the tests, `example-small` charges 0.50 per million input tokens and 1.50 per million output tokens. 1,000 input and 200 output tokens then cost 0.0005 + 0.0003 = **0.0008**.

> **These prices are made-up examples**, chosen so the arithmetic is easy to check by hand. They are not the real price of any model. Real prices differ by provider and change over time, which is why `prices` is passed in rather than written into the code.

---

## Why a technology leader wants this from day one

- **You can't explain a cost you never recorded.** Adding a log after a surprise bill means there's no history to explain it. Recording from the first prototype costs almost nothing.
- **It answers the budget questions.** Which task costs most? Which model? Is spend rising day by day? `total_by` answers each one.
- **It makes design choices measurable.** Sending 5 passages instead of 3 makes every prompt longer. A smaller model may be good enough for some tasks. The log shows what each choice costs.
- **A budget check turns a feeling into a number.** "It's cheap" becomes "we have spent 0.0163 of 0.02", early enough to act.

It's the same discipline as capacity planning on AS400: measure usage from the start, so growth is visible before it becomes a problem.

---

## The rules, in short

| Function | Main rules |
|---|---|
| `record_call` | Appends exactly five keys. Empty task → `ValueError`. Negative tokens → `ValueError` (0 is fine). Day must be exactly `YYYY-MM-DD` and a real date, or `ValueError`. If any rule fails, the log is unchanged. |
| `cost_of` | The formula above, not rounded. Unknown model → `KeyError` whose message names the model. |
| `total_by` | Groups by `"day"`, `"task"` or `"model"`; anything else → `ValueError`, checked first. Totals rounded with `round(x, 6)`. Empty log → `{}`. |
| `check_budget` | Returns `{"spent", "remaining", "over_budget"}`. `spent` and `remaining` rounded to 6 places. `over_budget` is True only if spent is **strictly** above budget. |

**Why round?** Computers store decimals in binary, so `0.1 + 0.1 + 0.1` gives `0.30000000000000004`. Rounding the totals to 6 places gives `0.3`. RPG's packed decimal fields avoid this. Python's ordinary floats don't. (Python's `decimal` module would, but rounding is enough here.)

**Why round only the totals?** Rounding each call first, then adding, can drift away from the true total over thousands of calls. Add first, round once.

---

## Running the tests

```bash
pytest tests/test_usage_log.py
```

Right now all 29 tests fail with `NotImplementedError: TODO: learner implements this`. That's expected. Each test has a comment above it saying what it proves: read those as your requirements. The `example_log()` helper's docstring works out each call's cost by hand: read it before you start on `cost_of`.

To work on one test at a time (see [PYTHON_BASICS.md](PYTHON_BASICS.md)):

```bash
pytest -x tests/test_usage_log.py
```

---

## Recommended order

1. **Read** the module docstring and the four function docstrings in `usage_log.py`. On paper, work out the cost of the three calls in `example_log()` and check them against its docstring.
2. **`record_call`, the happy path:** build the dictionary and append it. Make `test_record_call_appends_one_record`, `test_record_call_appends_in_order` and `test_record_call_allows_zero_tokens` pass.
3. **`record_call`, the simple checks:** empty task and negative tokens. Make `test_record_call_rejects_empty_task` and `test_record_call_rejects_negative_tokens` pass. Put the checks **before** the append, then `test_record_call_leaves_log_unchanged_on_error` passes too.
4. **`record_call`, the date:** make `test_record_call_rejects_bad_day` pass. Two checks are needed: the *shape* (hint: the `re` module's `fullmatch` with `\d{4}-\d{2}-\d{2}`) and a *real date* (hint: `datetime.date.fromisoformat`, which raises `ValueError` for `2026-02-30`). The shape check matters because `fromisoformat` accepts `20261217` on Python 3.11 and later.
5. **`cost_of`:** the formula, then the unknown model. Make the three `test_cost_of_...` tests pass. (Hint: check `if model not in prices` and raise your own `KeyError` with a clear message, rather than letting Python's plain one through.)
6. **`total_by`:** check the key first, then add up `cost_of` for each record into a dictionary, then round. Make the six `test_total_by_...` tests pass. (Hint: `totals.get(name, 0)` returns 0 the first time you see a name.)
7. **`check_budget`:** reuse `cost_of`. Make the four `test_check_budget_...` tests pass. Watch `test_check_budget_exactly_at_budget`: `>` versus `>=`.
8. **Try it in a notebook:** make an empty log, call `record_call` a few times with made-up numbers, and print `total_by` for each key and `check_budget`.

Ask for a review after steps 4 and 7.

---

## Later: connecting it to real calls

This step doesn't touch any model. Once the answer step calls a real model, most providers' replies report the input and output token counts used. Pass those to `record_call` after each call. Take prices from the provider's own published price list, keep them in one place (a small JSON file, for example), and note the date you checked them, because they change. Don't copy the example prices from this page.

The log here lives in memory and disappears when the program ends. Saving it to a file (JSON lines or CSV) is a natural next step, like moving from an in-memory work file to a physical file.
