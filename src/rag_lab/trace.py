"""Record what a run did, step by step, and how long each step took.

A RAG answer, and even more an agent's answer, is several steps: search
the documents, call the model, maybe use a tool, call the model again.
When the answer is wrong or slow, the final text alone doesn't tell you
why. A *trace* is the record of every step of one run:

    start_trace      ->  a new, empty trace for one run
    add_step         ->  one step appended: its kind, a detail, seconds
    summarise_trace  ->  total time, steps per kind, the slowest step
    format_trace     ->  the trace as readable lines of text

Why you need to see this:
    - Wrong answers: did search return the wrong passage, or did the
      model misread the right one? The trace shows what each step got.
    - Slow answers: is the time in search, in the model, or in a tool?
      You can only speed up the part you can see.
    - Agents: the model chooses its own steps. Without a trace you
      can't tell that it searched three times, or called a tool that
      failed and quietly tried again.
    - Cost: each "model" step is a paid call (see rag_lab.usage_log).
      Counting them per run shows where the money goes.

AS400 analogy: a job log (DSPJOBLOG). Every command the job ran is
listed in order, with its messages and times, so after a failure you
read down the log to find the step that went wrong. A trace is a job
log for one question.

Alteryx analogy: the Results window's messages after a run, where each
tool reports what it did and how long it took. You scan the times to
find the tool that makes the workflow slow.

A trace is a dictionary:
    {"name": "How quickly must risk data be available in a crisis?",
     "steps": [
         {"kind": "retrieve", "detail": "search bcbs239, k=3", "seconds": 0.12},
         {"kind": "model", "detail": "answer prompt", "seconds": 1.75},
     ]}

This module only records what it's told. Measuring the seconds (for
example with time.perf_counter() before and after a step) is the
caller's job, so the tests can pass exact, made-up times.
"""

KINDS = ("retrieve", "model", "tool", "other")


def start_trace(name: str) -> dict:
    """Return a new, empty trace for one run.

    Arguments:
        name  what the run is, usually the question being answered.

    Rules:
        - Return {"name": name, "steps": []}.
        - An empty name, or one of only spaces, raises ValueError.

    AS400 analogy: a new job starting, with an empty job log.
    """
    raise NotImplementedError("TODO: learner implements this")


def add_step(trace: dict, kind: str, detail: str, seconds: float) -> None:
    """Append one step to the trace.

    Arguments:
        trace    a trace made by start_trace. It is changed in place;
                 nothing is returned.
        kind     what sort of step: one of KINDS, "retrieve", "model",
                 "tool" or "other". Exact, lower case.
        detail   a short note of what the step did, e.g.
                 "search bcbs239, k=3" or "calculator 5 / 14".
        seconds  how long the step took. 0 is allowed.

    Rules:
        - Append {"kind": kind, "detail": detail, "seconds": seconds}
          to trace["steps"].
        - Any other kind (including "Model" with a capital, or "")
          raises ValueError, and the message lists the allowed kinds.
        - Negative seconds raise ValueError.
        - Check everything before appending. If a rule fails, the trace
          is left unchanged.

    AS400 analogy: one message written to the job log. The kinds are
    like a fixed set of message types: an unknown type is refused, so
    every report that reads the log can rely on them.
    """
    raise NotImplementedError("TODO: learner implements this")


def summarise_trace(trace: dict) -> dict:
    """Sum up a trace: total time, steps per kind, and the slowest step.

    Rules:
        - Return a dictionary with three keys:
              "total_seconds"  the sum of every step's seconds, rounded
                               to 6 decimal places with round(x, 6)
                               (0.1 + 0.2 is 0.30000000000000004 as a
                               float; rounding gives 0.3)
              "counts"         kind -> number of steps of that kind,
                               only for kinds that appear,
                               e.g. {"retrieve": 1, "model": 2}
              "slowest"        the step (the step's own dictionary)
                               with the most seconds. If two steps tie,
                               the FIRST one. None if there are no steps.
        - A trace with no steps gives
              {"total_seconds": 0.0, "counts": {}, "slowest": None}

    Alteryx analogy: a Summarize tool on the step rows: Sum of seconds,
    Count grouped by kind, and a Sort descending on seconds, keeping the
    first row. Careful: a sort that isn't "stable" can change the order
    of tied rows; here the first one must win.
    """
    raise NotImplementedError("TODO: learner implements this")


def format_trace(trace: dict) -> str:
    """Return the trace as text, one line per step.

    Rules:
        - The first line is the trace's name. Then one line per step,
          numbered from 1, in the order the steps were added:
              <number>. [<kind>] <detail> (<seconds> s)
          with seconds always shown to two decimal places (f"{x:.2f}").
          Example:
              How quickly must risk data be available in a crisis?
              1. [retrieve] search bcbs239, k=3 (0.12 s)
              2. [model] answer prompt (1.75 s)
        - Lines are joined with "\\n". There's no newline at the end.
        - A trace with no steps gives one line: "<name>: no steps".

    AS400 analogy: printing the job log (DSPJOBLOG OUTPUT(*PRINT)): the
    same entries, laid out for a person to read.
    """
    raise NotImplementedError("TODO: learner implements this")
