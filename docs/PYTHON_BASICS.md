# Python you'll need for the exercises

The exercise guides assume a few pieces of Python that they never explain. This page covers them, one short section each, in the same style as [LEARNING.md](../LEARNING.md). It follows items 4.7 to 4.13 of [AUDIT.md](AUDIT.md).

The examples are deliberately about other things, such as slicing the word "banking". None of them solves an exercise. Each runs offline with plain Python or pytest: paste it into a file and run it with `python file.py`, or `pytest file.py` for the test examples.

---

## Exceptions: `raise`, `try` / `except`

| | |
|---|---|
| **Plain meaning** | An *exception* is Python's way of saying "this went wrong, stop here". `raise` starts one. `try` / `except` catches one, so the program can deal with it instead of halting. |
| **AS400 analogy** | `raise` is like sending an escape message (`SNDPGMMSG ... MSGTYPE(*ESCAPE)`). `try` / `except` is `MONITOR` / `ON-ERROR` / `ENDMON`: the code under `try` is the monitored block, and `except` is the `ON-ERROR` branch. |
| **Alteryx analogy** | A Message tool set to "Error" stops the workflow with your message. Catching an exception is like sending the failing rows down a separate path instead of letting the whole run fail. |

**Raise one, and catch it:**

```python
def share(part, whole):
    if whole == 0:
        raise ValueError("whole must not be 0")
    return part / whole

print(share(1, 4))          # 0.25
try:
    share(1, 0)
except ValueError as err:   # err holds the exception; print shows its message
    print("Problem:", err)  # Problem: whole must not be 0
```

**Catch one error and raise another.** Sometimes the error Python raises isn't helpful to *your* caller. Catch it and raise a clearer one. `from err` keeps the original attached, so you can still see where it began:

```python
BRANCHES = {"LDN": "London", "MUM": "Mumbai"}

def branch_name(code):
    try:
        return BRANCHES[code]            # a missing key raises KeyError
    except KeyError as err:
        raise ValueError(f"unknown branch code {code!r}") from err

print(branch_name("MUM"))   # Mumbai
branch_name("XYZ")          # ValueError: unknown branch code 'XYZ'
```

The last line stops the program on purpose. The traceback (Python's error report) shows the `KeyError` first, then "The above exception was the direct cause of the following exception", then your `ValueError`. That's `from err` at work. In RPG terms: `ON-ERROR` catches the CPF message, then you send your own escape message with a clear text.

---

## `lambda`: a one-line function with no name

| | |
|---|---|
| **Plain meaning** | `lambda x: x * 2` is a tiny function written in one line: it takes `x` and returns `x * 2`. Use it when you need a function only once, usually to hand to something else. |
| **AS400 analogy** | No direct equivalent. The nearest is a one-line subprocedure that just calls another one with a fixed extra parameter. |
| **Alteryx analogy** | An expression typed straight into a Formula tool, rather than a saved macro. |

```python
double = lambda x: x * 2
print(double(21))                              # 42

words = ["banking", "risk", "data"]
print(sorted(words, key=lambda w: len(w)))     # ['risk', 'data', 'banking']

def label(text, prefix):
    return f"{prefix}: {text}"

note = lambda t: label(t, "Note")   # takes one argument, fills in the other
print(note("check the source"))     # Note: check the source
```

The last pattern, wrapping a two-argument function so it takes one, is the shape the agent guide uses for `search_documents`.

---

## Type hints: labels, not rules

| | |
|---|---|
| **Plain meaning** | In `def add(a: int, b: int) -> int:`, `a: int` says "`a` should be an integer", and `-> int` says "this returns an integer". `list[str]` means "a list of strings". |
| **AS400 analogy** | They look like `DCL-S` or `LIKE`, but **Python doesn't enforce them**. RPG refuses to compile if you move text into a packed field. Python runs the code anyway and only fails if an operation can't be done. |
| **Alteryx analogy** | A note on a tool saying what each field should hold, not the field's actual data type. |

```python
def add(a: int, b: int) -> int:
    return a + b

print(add(2, 3))            # 5
print(add("bank", "ing"))   # banking: no error, although the hints say int
```

They are still worth reading. They tell you what each stub expects and what it must return. Tools such as VS Code's Python extension use them to warn you as you type.

---

## Slicing and `range(start, stop, step)`

| | |
|---|---|
| **Plain meaning** | `text[start:end]` takes the characters from position `start` up to, **but not including**, `end`. Positions start at 0. `range(start, stop, step)` produces the numbers from `start`, adding `step` each time, stopping **before** `stop`. |
| **AS400 analogy** | Slicing is `%SUBST`, but with two differences: positions start at 0 instead of 1, and you give an end position instead of a length. `range` is a `FOR i = start TO stop-1 BY step` loop counter. |
| **Alteryx analogy** | `Substring([Field], start, length)` in a Formula tool (also 0-based), and the Generate Rows tool for `range`. |

```python
word = "banking"         # b=0 a=1 n=2 k=3 i=4 n=5 g=6
print(word[0:4])         # bank   (positions 0, 1, 2, 3)
print(word[4:])          # ing    (no end means "to the end")
print(word[-3:])         # ing    (negative counts from the end)
print(word[5:100])       # ng     (an end past the text is not an error)

print(list(range(5)))          # [0, 1, 2, 3, 4]
print(list(range(2, 6)))       # [2, 3, 4, 5]
print(list(range(0, 10, 3)))   # [0, 3, 6, 9]

for i in range(0, len(word), 2):
    print(i, word[i])          # 0 b, 2 n, 4 i, 6 g
```

`list(...)` is there only so `print` shows the numbers. In a `for` loop you use `range` directly.

---

## pytest tools: `parametrize`, fixtures, `tmp_path`, `monkeypatch`

| | |
|---|---|
| **Plain meaning** | Helpers that pytest gives your tests. **`parametrize`** runs one test once per row of inputs. A **fixture** is a setup function: name it as a test's argument and pytest runs it first and passes in what it returns. **`tmp_path`** is a built-in fixture: a new empty folder for each test. **`monkeypatch`** swaps something for a fake during one test only, then puts it back. |
| **AS400 analogy** | `parametrize` is one test program run against several rows of a test file. A fixture is the setup CL that runs before each test (`CRTDUPOBJ` of a clean test file). `tmp_path` is a fresh scratch library per run. `monkeypatch` is putting a test library with a stub ahead of the real one in the library list, for one run only. |
| **Alteryx analogy** | `parametrize` is a Text Input with one row per test case. `monkeypatch` is temporarily wiring a Text Input in place of the live Input Data tool. |

```python
import random

import pytest


# Runs once per row: pytest counts these as three separate tests.
@pytest.mark.parametrize("word, expected", [
    ("bank", "BANK"),
    ("Risk", "RISK"),
    ("", ""),
])
def test_upper(word, expected):
    assert word.upper() == expected


# A fixture: any test that names "branches" as an argument gets this dictionary.
@pytest.fixture
def branches():
    return {"LDN": "London", "MUM": "Mumbai"}


def test_has_two_branches(branches):
    assert len(branches) == 2


# pytest.raises: the test passes only if the block raises that error.
def test_unknown_code_raises(branches):
    with pytest.raises(KeyError):
        branches["XYZ"]


# tmp_path: an empty folder that exists only for this test.
def test_write_and_read_back(tmp_path):
    note = tmp_path / "note.txt"
    note.write_text("public data only")
    assert note.read_text() == "public data only"


def pick_branch():
    return random.choice(["LDN", "MUM"])


# monkeypatch: random.choice is replaced by a fake for this test only.
def test_pick_branch_with_fake_choice(monkeypatch):
    monkeypatch.setattr(random, "choice", lambda options: options[0])
    assert pick_branch() == "LDN"
```

`parametrize` is why one test function can show up as several failures. With `pytest -v`, each row gets its own name in square brackets, such as `test_upper[bank-BANK]`.

---

## Reading a small class in a test

| | |
|---|---|
| **Plain meaning** | A **class** is a template that bundles some data with the functions that use it. Each object made from it keeps its own copy of the data. You don't need to write classes for these exercises, but some tests use one as a fake. |
| **AS400 analogy** | Roughly a service program with its own global variables: `__init__` is the initialisation that sets them, and the methods are its exported procedures. Each object is like a separate activation with its own copy of the variables. |
| **Alteryx analogy** | A macro with its own settings: each copy you drop on the canvas is configured separately. |

```python
class Greeter:
    """Says hello, and remembers who it greeted."""

    def __init__(self, greeting):
        self.greeting = greeting      # stored on this object
        self.names_seen = []

    def __call__(self, name):
        self.names_seen.append(name)
        return f"{self.greeting}, {name}!"


hello = Greeter("Hello")    # makes an object: runs __init__ with greeting="Hello"
print(hello("Asha"))        # Hello, Asha!  (calling the object runs __call__)
print(hello("Ben"))         # Hello, Ben!
print(hello.names_seen)     # ['Asha', 'Ben']
```

| Part | Meaning |
|---|---|
| `class Greeter:` | Defines the template. Making an object from it is like calling a function: `Greeter("Hello")`. |
| `__init__` | Runs once when an object is made. It sets up the object's data. |
| `self` | "This object". `self.greeting` is this object's own `greeting`. Python fills `self` in for you, so you never pass it yourself. |
| `__call__` | Lets you use the object as if it were a function: `hello("Asha")`. That's how a fake model can be passed where a function is expected, and still record what it was given. |

---

## How to read a pytest failure

| | |
|---|---|
| **Plain meaning** | When a test fails, pytest shows the line that failed, what it expected and what it got. Read from the bottom up: the summary names the test, and the `E` lines give the reason. |
| **AS400 analogy** | Like reading a job log after a failure: find the escape message, then look at the statement it points to. |
| **Alteryx analogy** | The Results window: the red error message, and the tool it names. |

Here is a real failure from a two-line test file:

```
    def test_slice():
>       assert "banking"[0:3] == "bank"
E       AssertionError: assert 'ban' == 'bank'
E
E         - bank
E         ?    -
E         + ban

test_fail.py:2: AssertionError
```

- The **`>`** marks the line that failed.
- The **`E`** lines give the error. Here, the left side was `'ban'` and the right side `'bank'`.
- In the **diff**, `-` is the expected value (the right of `==`), and `+` is what your code actually produced. The `?` line points at the difference: the final `k` is missing, because `[0:3]` stops before position 3.
- **`test_fail.py:2`** is the file and line number.

For lists, pytest names the first position that differs: `At index 2 diff: 3 != 4`.

While a stub is still empty, every one of its tests ends with `E   NotImplementedError: TODO: learner implements this`. That's the starting point, not a bug.

**Useful commands:**

Run one test file:

```bash
pytest tests/test_chunker.py
```

Run one test, by file name, then `::`, then the test name:

```bash
pytest tests/test_chunker.py::test_zero_overlap
```

Stop at the first failure, so you can deal with one problem at a time:

```bash
pytest -x tests/test_chunker.py
```

Show each test's name and result on its own line, including each `parametrize` row:

```bash
pytest -v tests/test_tools.py
```
