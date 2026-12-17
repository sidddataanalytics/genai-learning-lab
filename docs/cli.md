# The command line: one command that runs the whole job

So far, each RAG step is a separate function you call from Python: download, chunk, embed, store, search, answer. The **command line** joins them, so the whole job runs from the terminal:

```bash
python -m rag_lab index
```

```bash
python -m rag_lab ask "What does BCBS 239 say about data accuracy?"
```

```bash
python -m rag_lab ask "What does BCBS 239 say about data accuracy?" --k 5
```

The first command prepares the documents once. The second answers a question. The third does the same with 5 passages instead of the default 3.

Everything for this step is in two files, with no logic yet. Each function only says `raise NotImplementedError`:

- `src/rag_lab/cli.py`: `build_parser`, `run_index`, `run_ask` and `main`.
- `src/rag_lab/__main__.py`: two lines that make `python -m rag_lab` call `main`. It's already complete; you don't need to change it.

You write the code. `tests/test_cli.py` tells you when it's right.

---

## The idea in plain language

| | |
|---|---|
| **Plain meaning** | One command, with a few words after it, that runs a whole job from start to finish and reports whether it worked. |
| **AS400 analogy** | A **CL command with parameters**. `CPYF FROMFILE(A) TOFILE(B) MBROPT(*REPLACE)` runs a complete job; the parameters change how. Here, `ask` and `index` are like two different commands, the question is a required parameter, and `--k` is an optional one with a default, like `MBROPT` defaulting to `*NONE`. `--help` is the F4 prompt: it lists what the command accepts. |
| **Alteryx analogy** | Running a saved workflow from the command line, or as an **Analytic App**: the questions on the app's interface become the options on the command. The workflow itself doesn't change; the user only fills in the blanks. |

### Two jobs: `index` and `ask`

```
index:  data/processed/*.txt  ->  chunk_text  ->  build_index        (prepare once)
ask:    question  ->  search  ->  answer_question  ->  printed answer (each question)
```

These are the two halves of RAG from the README diagram. `index` is the overnight batch job that builds the file; `ask` is the online inquiry that reads it.

### Exit codes: how a command reports success

Every command hands back a number when it finishes, called its **exit code**. Scripts and schedulers read it to decide what happens next.

| Code | Meaning | Example |
|---|---|---|
| 0 | it worked | the answer was printed |
| 1 | it couldn't do the job | no index yet; no documents to index |
| 2 | the input was wrong | an empty question; `--k 0` |

In AS400 terms, it's like a job ending normally versus ending with an escape message that a CL program catches with `MONMSG`. In Alteryx, it's the difference between "completed" and "completed with errors" in the results log.

### Friendly messages, not tracebacks

When a Python program meets an error nobody handles, it stops and prints a **traceback**: several lines naming files and line numbers. That helps a programmer, but it frightens a user. The rules ask you to catch the two expected problems (an empty question, and asking before `index` has been run) and print one clear sentence instead, like a message line at the bottom of a 5250 screen rather than a program dump.

Problem messages go to **standard error** (`print(..., file=sys.stderr)`); the answer goes to **standard output** (a plain `print`). They both appear on screen, but a script can keep them apart, like sending the job log and the spooled report to different places.

### Where the language model comes from

`ask` needs a language model to write the answer. This project doesn't connect to one yet, and it shouldn't need an API key to run its tests. So `cli.py` has a setting at the top, `LLM = None`. Until you set it to a real model function, `ask` prints "no language model is connected yet" and returns 1. The tests set it to a fake.

---

## argparse in a few lines

`argparse` is part of Python's standard library. It reads the words typed after the command, checks them, and hands them to your code as named values. It also writes the `--help` text and reports wrong input for you.

| Piece | What it does |
|---|---|
| `argparse.ArgumentParser(prog="...")` | creates the parser: the description of what the command accepts |
| `parser.add_argument("name")` | a **positional** argument: required, read by position |
| `parser.add_argument("--opt", type=int, default=3)` | an **option**: optional, named, with a type and a default |
| `parser.add_subparsers(dest="command", required=True)` | lets the first word choose between **subcommands**, each with its own arguments; the chosen word is stored under `dest` |
| `subparsers.add_parser("word", help="...")` | adds one subcommand and returns its own parser, to which you add that subcommand's arguments |
| `parser.parse_args(list_of_words)` | does the reading; returns an object with one attribute per argument, e.g. `args.opt` |

A tiny example, not this project's:

```python
parser = argparse.ArgumentParser(prog="greet")
parser.add_argument("name")
parser.add_argument("--times", type=int, default=1)
args = parser.parse_args(["Asha", "--times", "2"])
# args.name is "Asha", args.times is 2 (a number, because of type=int)
```

Two behaviours to know:

- When the input is wrong (a missing argument, or `--times abc`), argparse prints a usage message and **stops the program itself**, with exit code 2. In a test, that shows up as `SystemExit`.
- `parse_args(None)` reads the real command line. That's why `main(argv=None)` can be tested with a list of words and still work for real when given nothing.

The official guide is the [argparse tutorial](https://docs.python.org/3/howto/argparse.html) in the Python documentation.

---

## Why the imports go inside the functions

The rules say: import project modules **inside** each function, for example `from rag_lab.retriever import search` as the first line of the body, not at the top of `cli.py`. Two reasons:

1. **The command still starts** when `chromadb` or `sentence-transformers` isn't installed, so `--help` always works.
2. **The tests can swap in fakes.** A test replaces, for example, `rag_lab.answer.answer_question` with a fake for its duration. An import inside the function looks the name up each time it runs, so it finds the fake. An import at the top would have copied the real one when the file was loaded.

In RPG terms, it's like resolving a program by name at `CALL` time, through the library list, rather than binding it into the program when you compile.

---

## An order to implement it

The command line only joins other steps, so do these first: the chunker, embedder, retriever and answer step (roadmap steps 2 to 4 and 7).

1. **`build_parser`.** Make the four `test_parser_*` tests pass. Then try it in a notebook or Python prompt: `cli.build_parser().parse_args(["ask", "hello"])`.
2. **`main`.** Make the three `test_main_*` tests pass. They replace `run_index` and `run_ask` with fakes, so you can write `main` before those two work.
3. **Check `python -m rag_lab --help`** in the terminal. `test_python_m_rag_lab_help` should now pass.
4. **`run_ask`.** Make the `test_ask_*` tests pass. Do the two input checks first, then the normal path, then the `LookupError` case.
5. **`run_index`.** Make the `test_index_*` tests pass. Hint: `Path.glob("*.txt")` finds the files; `sorted(...)` puts them in name order.
6. **Run it for real.** Run `python -m rag_lab.download`, then `python -m rag_lab index`. Asking before you've indexed should give the friendly message, not a traceback.
7. **Connect a language model** (roadmap step 7), set `LLM` in `cli.py`, and ask your first real question. Keep any API key in `.env`, never in the code.
