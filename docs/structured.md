# Structured replies: getting checked JSON from a language model

Free text is fine for a person to read. A program needs **fields**: an answer, a page number, a yes/no flag. So you ask the model to reply in **JSON** (a text format for named fields, like one record with field names), for example:

```json
{"answer": "Within the agreed time", "page": 7, "confident": true}
```

The catch: **a model's reply can't be trusted to have that shape.** This step checks every reply and, if it's wrong, tells the model what to fix.

Everything is in one file, with no logic yet. Each function only says `raise NotImplementedError`:

- `src/rag_lab/structured.py`: `parse_json_reply`, `validate_fields` and `get_structured`.

You write the code. `tests/test_structured.py` tells you when it's right. Nothing here calls a model or needs an API key.

---

## Why model replies go wrong

A language model predicts likely text. It doesn't follow a record layout the way a compiled program does. Asked for JSON, it will often:

| What the model does | Example |
|---|---|
| Wraps it in code fences | three backticks and `json` on the line before `{"page": 7}`, three backticks after |
| Adds chatty prose | `Sure! Here is the JSON: {"page": 7} Hope that helps.` |
| Leaves out a field | `{"answer": "..."}` with no `page` |
| Sends the wrong type | `"page": "7"` (text), or `"page": true` |
| Breaks the JSON | `{'page': 7}` (single quotes), or a missing `}` |

Each of these would crash, or quietly corrupt, the code that uses the reply. So the reply is checked first, the way you'd never trust an input file from another system without validating it.

---

## The three functions

```
reply text      ->  parse_json_reply  ->  dict (or ValueError)
dict + schema   ->  validate_fields   ->  list of problems ([] = valid)
prompt + llm    ->  get_structured    ->  checked dict, retrying with the problems
```

### 1. `parse_json_reply`: find the object

| | |
|---|---|
| **Plain meaning** | Find the first `{`, read one complete JSON object from there, and ignore everything around it. If there's no object, or it's broken, raise `ValueError` with a clear message. |
| **AS400 analogy** | Reading a record from a flat file whose layout you don't trust: map it onto the data structure, or reject it with a message, rather than letting a decimal data error halt the program. |
| **Alteryx analogy** | A RegEx or Text To Columns tool pulling the useful part out of a messy text field, then a JSON Parse tool. |

The tricky case is a `}` inside a string, such as `{"note": "use } with care"}`. Searching for the next `}` by hand cuts the object short. The docstring names the standard-library function that reads exactly one JSON value for you.

### 2. `validate_fields`: check the fields

| | |
|---|---|
| **Plain meaning** | Compare the dict with a **schema**, a dictionary of field name → required type, such as `{"answer": str, "page": int, "confident": bool}`. Return a list of problems in plain English. An empty list means valid. |
| **AS400 analogy** | **Field validation on input**: a display file's `VALUES`, `RANGE` and `CHECK` keywords, or the edit checks in an RPG program before a `WRITE`. Each failing field gets its own error message. |
| **Alteryx analogy** | **A reject file**: a Filter or Test tool sends failing rows down the F path, with a reason column, instead of into the report. |

The problems are worded exactly, so they can be tested and sent back to the model:

```
missing key 'page'
'page' should be int, got str
```

**The bool trap.** In Python, `True` behaves like `1`, so `isinstance(True, int)` is `True`. A model sending `"page": true` has made a mistake, so for an `int` field, a bool must be reported: `'page' should be int, got bool`.

Extra keys the schema doesn't mention are allowed. A model adding `"source": "bcbs239"` does no harm.

### 3. `get_structured`: ask, check, and retry

| | |
|---|---|
| **Plain meaning** | Call the model. Parse and validate the reply. If there are problems, call it again with the original prompt plus the list of problems, up to `max_retries` more times. If it's still wrong, give up with a `ValueError` naming the last problems. |
| **AS400 analogy** | The screen loop: `EXFMT`, validate, and if anything's wrong, redisplay the screen with error messages on the fields. A counter stops it looping forever. |
| **Alteryx analogy** | An Iterative Macro that feeds the rejects back in for another pass, with a maximum number of iterations. |

**Why send the problems back?** A model fixes a reply far more often when told exactly what was wrong ("missing key 'page'") than when simply asked again. It's the difference between an error message on the field and a screen that just beeps.

**Why only the latest problems?** Each retry is built from the original prompt, not from the last retry's prompt. Otherwise the prompt grows with every attempt, costing more tokens (see [usage_log.md](usage_log.md)) and showing the model old problems it has already fixed.

**Why a limit?** Every retry is another paid call. If a model can't get the shape right in three tries, a fourth rarely helps. Fail clearly, and look at the prompt.

---

## Running the tests

```bash
pytest tests/test_structured.py
```

Right now all 23 tests fail with `NotImplementedError: TODO: learner implements this`. That's expected. Each test has a comment above it saying what it proves: read those as your requirements.

The tests use `ScriptedLLM`, a fake model that returns prepared replies in order and records every prompt it was sent. That's how a test can check what your retry prompt said. If the class looks unfamiliar, see "Reading a small class in a test" in [PYTHON_BASICS.md](PYTHON_BASICS.md).

Some tests use `pytest.raises(ValueError, match="...")`. That passes only if a `ValueError` is raised **and** its message contains that text, so the wording of your messages matters.

---

## Recommended order

1. **Read** the module docstring and the three function docstrings in `structured.py`. In a Python prompt, try `import json`, then `json.loads('{"page": 7}')` and `json.loads("{'page': 7}")`, and look at the error.
2. **`parse_json_reply`, the simple cases:** find the first `{` and read from there. Make `test_parse_plain_object`, `test_parse_fenced_object` and `test_parse_object_inside_prose` pass. (Hint: `text.find("{")` returns -1 when there's none.)
3. **`parse_json_reply`, reading exactly one object:** make `test_parse_takes_first_object` and `test_parse_braces_inside_strings_and_nesting` pass. (Hint: `json.JSONDecoder().raw_decode(text, start)`.)
4. **`parse_json_reply`, the errors:** make `test_parse_no_object` and `test_parse_invalid_json` pass. Catch `json.JSONDecodeError` and raise your own `ValueError`. Remember that `[1, 2]` is valid JSON but not an object.
5. **`validate_fields`:** loop over the schema. Make the six `test_validate_...` tests pass, leaving `test_validate_bool_is_not_int` until last. (Hint: `type(value).__name__`.)
6. **`get_structured`, one call:** call `llm`, parse, validate, return. Make `test_get_structured_first_reply_good` pass.
7. **`get_structured`, the retries:** build the retry prompt from the original prompt and the latest problems. Count the calls. Make the other six `test_get_structured_...` tests pass. Check `max_retries` before the first call.
8. **Try it in a notebook** with your own small scripted `llm`: for example, one that sends prose with no JSON first, then a correct reply.

Ask for a review after steps 4 and 7.

---

## Later: with a real model

Some model providers offer a "JSON mode" or "structured output" setting that makes broken JSON much rarer. It's still worth checking the fields yourself: a reply can be valid JSON with the wrong fields, and the check costs almost nothing. The answer step ([answer.md](answer.md)) could later use `get_structured` to return the answer and its cited passage numbers as fields instead of free text.
