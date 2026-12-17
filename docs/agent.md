# Agents: letting the model decide what to do next

In the plain RAG flow, the steps are fixed: you always search, then you always ask the LLM (that's the answer step, [answer.md](answer.md), once you've written it). An **agent** hands that decision to the model. The model looks at the question and decides for itself whether to search the documents, use a calculator, or simply answer.

Everything for this step is in two files, with no logic yet. Each function only says `raise NotImplementedError`:

- `src/rag_lab/tools.py`: the tools (`calculator`, `search_documents`) and `TOOLS`, their descriptions.
- `src/rag_lab/agent.py`: `run_agent`, the loop.

You write the code; `tests/test_tools.py` and `tests/test_agent.py` tell you when it's right.

---

## The think → act → observe loop

| | |
|---|---|
| **Plain meaning** | A loop. Each time round, the model reads everything so far and chooses one action: use a tool, or give the final answer. A tool's result is added to the conversation, and the model gets another turn. |
| **AS400 analogy** | An interactive program's main loop: `DOW` not finished → `EXFMT` a screen → read what was keyed → `SELECT`/`WHEN` on the option → call the right subprocedure → show the result → loop. In an agent, the model is the operator choosing the option. |
| **Alteryx analogy** | An Iterative Macro: each pass sends its output back in as the next input, until a condition says stop or the maximum number of iterations is reached. |

One pass is one **step**:

| Step | What happens | AS400 picture |
|---|---|---|
| **Think** | Call `llm(history)`. The model reads the whole conversation so far. | The operator looks at the screen. |
| **Act** | The reply is either "run this tool with this input" or "here's my final answer". | The operator keys an option. |
| **Observe** | The tool runs. Its result is appended to the history, so the model sees it next time. | The program shows the result on the next screen. |
| **Repeat** | Back to Think, until there's a final answer or `max_steps` is reached. | `ENDDO`, with a safety counter. |

### A worked example

Question: *"BCBS 239 has 14 principles. What share of them is about risk reporting?"*

```
step 1  think:   "I need the document."      act: search_documents("risk reporting principles")
        observe: "[1] ... Principles 7 to 11 cover risk reporting practices ..."
step 2  think:   "That's 5 of 14."           act: calculator("5 / 14")
        observe: "0.35714285714285715"
step 3  think:   "I have what I need."       act: final answer "About 36% (5 of the 14 principles)."
```

The model chose both tools itself. Nobody wrote "search, then calculate" in the code.

---

## The pieces

### The history: a list of messages

The history is how the loop remembers. It's a Python **list** of **dictionaries** (a dictionary is a set of named fields, like one record with field names). It starts with two messages and only ever grows:

```python
{"role": "system",    "content": "You can use these tools: calculator, search_documents ..."}
{"role": "user",      "content": "What is 2 + 3?"}
{"role": "assistant", "content": {"action": "tool", "name": "calculator", "input": "2 + 3"}}
{"role": "tool",      "name": "calculator", "content": "5"}
```

AS400 picture: a job log. Each message is a new entry at the bottom, and the model reads the whole log every step.

### The `llm` contract

`llm` is any function that takes the history and returns one of two dictionaries:

```python
{"action": "tool",  "name": "calculator", "input": "2 + 3"}   # please run a tool
{"action": "final", "answer": "It is 5"}                      # I'm done
```

This agreement on inputs and outputs is called a **contract**. In AS400 terms it's the parameter list (`*ENTRY PLIST`, or a prototype) that a called program must match. Any function that keeps to it can be plugged in: a real model, or the fake used in the tests.

### The tools

A tool is a function that takes one string and returns one string.

| Tool | What it does | Analogy |
|---|---|---|
| `calculator` | Works out simple arithmetic such as `(2 + 3) * 4`. | A CL command with tight parameter validation. |
| `search_documents` | Runs the retriever's search and numbers the passages. | A subprocedure that reads the vector store and formats the result. |

`TOOLS` holds each tool's name and a short description. The model can only choose tools it knows about, so `run_agent` lists them in the first (system) message. That's like the option list printed at the bottom of a menu screen.

**Why the calculator must not use `eval()`.** `eval()` runs *any* Python code. The calculator's input comes from the model, and the model's words can come from a document or a user. Text such as `__import__('os').remove('important.txt')` would be run. So the calculator allows only digits, `.`, spaces, `+ - * /` and brackets, and refuses everything else with `ValueError`. It's like validating a screen field against a list of allowed values before using it, instead of passing it straight to `QCMDEXC`.

### The safety rules in `run_agent`

| Rule | Why |
|---|---|
| Stop after `max_steps` with a message starting `Stopped:` | A model can get stuck asking for tools forever. Like a maximum iteration count on an Alteryx Iterative Macro, or a loop counter in RPG. |
| An unknown tool name goes back to the model as `Error: unknown tool ...` | Models sometimes invent tool names. Telling the model lets it correct itself. Crashing would lose the whole conversation. |
| A tool that raises an error goes back as `Error: ...` | Same idea: `calculator("2 +")` shouldn't stop the agent. Think of `MONITOR`/`ON-ERROR` in RPG. |
| Every tool result is appended to the history | Otherwise the model never sees what its tool returned and would ask again. |

---

## Why the tests use a fake model

The tests never call a real language model. They use `ScriptedLLM`, a small class that returns a prepared list of replies, one per call, and records what it was shown.

- **Same result every time.** A real model can answer differently on each run. A test must give the same result every time, or a failure tells you nothing.
- **It tests *your* loop, not the model.** The question is "does `run_agent` follow the rules?", not "is the model clever?". With a script, each test knows exactly which reply comes next: "ask for the calculator, then answer", or "ask for a tool that doesn't exist".
- **No network, no account, no API key, no cost**, and the tests run in a fraction of a second.

AS400 picture: testing a program with a stub that returns fixed values, instead of calling the live system it would talk to in production. Alteryx picture: a Text Input tool with hand-made rows feeding your workflow, instead of the live database.

The agent tests also pass **fake tools**: the "calculator" always returns `"5"`. That keeps the agent tests separate from the calculator tests. A bug in your calculator then fails `test_tools.py`, not `test_agent.py`, so you know where to look.

---

## Running the tests

```bash
pytest tests/test_tools.py
```

```bash
pytest tests/test_agent.py
```

Right now they fail with `NotImplementedError: TODO: learner implements this`. That's expected. One test, `test_tools_describes_both_tools`, already passes, because `TOOLS` is data rather than a function. Each test has a comment above it saying what it proves: read those as your requirements.

---

## Recommended order

**Python you'll need** (from [PYTHON_BASICS.md](PYTHON_BASICS.md)): [exceptions](PYTHON_BASICS.md#exceptions-raise-try--except) for the calculator's `ValueError` and for catching tool errors, [`lambda`](PYTHON_BASICS.md#lambda-a-one-line-function-with-no-name) for wrapping `search_documents`, [reading a small class](PYTHON_BASICS.md#reading-a-small-class-in-a-test) for `ScriptedLLM` in the tests, [pytest tools](PYTHON_BASICS.md#pytest-tools-parametrize-fixtures-tmp_path-monkeypatch) for `parametrize`, and [how to read a pytest failure](PYTHON_BASICS.md#how-to-read-a-pytest-failure).

1. **Read** the docstrings in `tools.py` and `agent.py`, and work through the worked example above on paper.
2. **`search_documents`** first: it's the simplest. Make the three `test_search_documents_...` tests pass.
3. **`calculator`, safety first:** make `test_calculator_rejects_bad_input` pass for `""`, `"abc"` and `"__import__('os')"` by checking the characters. Then handle `"2 ** 3"`.
4. **`calculator`, the arithmetic:** make `test_calculator_answers` pass without `eval()`. The docstring's hint points to Python's `ast` module. Finally, handle `"2 +"` and `"1 / 0"`, which must become `ValueError` too.
5. **`run_agent`, the start:** build the two-message history, call `llm` once and return a final answer. Make `test_answers_directly` pass.
6. **`run_agent`, one tool:** handle `"action": "tool"`, append both messages and loop. Make `test_uses_calculator_once_then_answers` pass.
7. **`run_agent`, the safety rules:** make `test_unknown_tool_is_reported_to_model`, `test_tool_error_is_reported_to_model`, `test_stops_after_max_steps` and `test_default_max_steps_is_five` pass.
8. **Try it in a notebook** with your own small scripted `llm` and the real tools. Wrap `search_documents` so it takes one string: `lambda q: search_documents(q, search)`.

Ask for a review after steps 4 and 7. Connecting a real model comes later and will need an API key in `.env`. Nothing in this step calls one.
