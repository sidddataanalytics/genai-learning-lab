# Conversation memory: keeping a long chat within the model's limit

A language model **remembers nothing between calls**. When the agent (see [agent.md](agent.md)) asks the model its next question, it sends the whole conversation again: the system message, every question, every answer, every tool result. That works for five turns. After fifty, the conversation no longer fits in what the model can read at once, and every extra word costs time and money.

**Conversation memory** decides what to send when it can't all go. This project has three building blocks, all in one file, with no logic yet. Each function only says `raise NotImplementedError`:

- `src/rag_lab/memory.py`: `trim_history`, `summarise_old` and `facts_to_text`.

You write the code. `tests/test_memory.py` tells you when it's right. The docstrings have worked examples with small numbers.

---

## The idea in plain language

| | |
|---|---|
| **Plain meaning** | The model has a fixed reading window (its **context window**). When the conversation outgrows it, you choose: drop the oldest turns, squeeze them into a summary, or keep a few key facts on the side. |
| **AS400 analogy** | A fixed-length data structure passed on a `CALL`: whatever doesn't fit isn't there. Trimming is like keeping only the newest entries of a history log (QHST). Summarising is month-end processing that replaces detail transactions with one summary record. Facts are a **data area** (`DTAARA`): a small named value that survives whatever else is cleared. |
| **Alteryx analogy** | Trimming is a **Sample** tool set to "Last N records". Summarising is a **Summarize** tool on the older rows, then a **Union** with the recent ones. Facts are a small **Text Input** table of settings, joined onto every run. |

### The three, and what each one loses

| Building block | What it does | What is lost |
|---|---|---|
| `trim_history` | keeps the newest messages that fit a word budget, plus the system message | everything older, **completely**. If the user named their document 20 turns ago, the model no longer knows. |
| `summarise_old` | replaces older messages with one "Summary: ..." message | exact wording and detail. A summary can also be **wrong**, if the summariser misread something, and a summary of a summary loses more again. |
| `facts_to_text` | turns a small dictionary of key facts into text for the system message | nothing from the facts themselves, but only what you chose to record. It's only as good as that choice. |

They work together. A typical pattern is to keep the key facts in the system message, summarise the old turns, and trim as a final safety net.

**Words, not tokens.** Real models count **tokens** (word pieces), not words. Counting words keeps this exercise simple; the idea is the same.

---

## Rules worth reading twice

- **Never change the input list.** Both functions return a *new* list. In RPG terms, don't change a parameter passed by reference that the caller still relies on. The tests check this.
- **The system message is protected only if it's first.** A later system message, such as a summary, is treated like any other turn by `trim_history`, so it can be trimmed away.
- **Trimming stops at the first message that doesn't fit.** It doesn't skip a long message to squeeze in an older, shorter one. The kept turns stay an unbroken stretch of the conversation, so the model never sees an answer without its question.
- **No call when there's nothing to summarise.** In real use, `summarise_fn` calls a model, which costs money. Calling it with an empty list would be waste.

---

## A little Python you'll need

| Python | What it does |
|---|---|
| `len(text.split())` | the number of words in a text |
| `messages[0]`, `messages[1:]`, `messages[-1]` | the first message, all but the first, the last |
| `messages[-3:]` | the last 3 messages. Careful: `messages[-0:]` is the **whole** list, not an empty one, so handle `keep_last = 0` with care. |
| `reversed(items)` | goes through a list from the end, newest first |
| `list(items)` or `items[:]` | a new list with the same messages: a copy, so the input stays as it was |
| `sorted(d)` | the keys of a dictionary, sorted |
| `"\n".join(lines)` | joins lines with a new line between them, and none at the end |

[PYTHON_BASICS.md](PYTHON_BASICS.md) covers raising `ValueError` and other basics.

---

## An order to implement it

These functions don't need a model or Chroma, so you can do them at any time. Run one group of tests at a time, for example `pytest tests/test_memory.py -k facts`.

1. **`facts_to_text`.** The simplest. Get the sorted lines right, then the empty dictionary.
2. **`trim_history`, the checks.** `max_words` below 1 raises `ValueError` first, then the empty list. Then split the work: is there a leading system message? The last message is always kept.
3. **`trim_history`, the budget.** Go backwards from the second-to-last message, adding each one while it fits, and stop at the first that doesn't. Work through the worked example by hand (12, 13 and 17 words) and compare it with the tests.
4. **`trim_history`, the order and copy.** Make sure the kept messages come back oldest first, in a new list. `test_trim_does_not_change_input` and `test_trim_everything_fits` check this.
5. **`summarise_old`.** Check `keep_last`, separate the leading system message, then split the rest into "older" and "the last keep_last". If there are no older messages, return a copy without calling `summarise_fn`. Watch out for `keep_last = 0` (see the table above).
6. **Connect it** (once the agent and the answer step work). Before each call to the model, add `facts_to_text(...)` to the system message, then call `summarise_old` or `trim_history` on the history. Remember that the agent's tool-request messages hold a dictionary as their content, so turn them into text first. Then run a long conversation and see what the model still remembers.
