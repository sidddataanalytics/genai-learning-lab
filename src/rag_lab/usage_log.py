"""Keep a record of every language-model call, and what it cost.

Each call to a language model is charged by the *token* (a token is a
piece of a word, roughly 3 to 4 characters of English). The model reads
your prompt (input tokens) and writes its reply (output tokens), and
the two are usually priced differently. This module keeps a ledger of
calls and adds up their cost:

    each model call  ->  record_call   ->  one record appended to the log
    one record       ->  cost_of       ->  its cost
    the whole log    ->  total_by      ->  cost per day, task or model
    the whole log    ->  check_budget  ->  spent, remaining, over budget?

AS400 analogy: job accounting. With QACGJRN switched on, the system
writes a journal entry for every job: who ran it, how much CPU and I/O
it used. At month end you summarise the journal to charge each
department back. Here, each record is one journal entry, and total_by
is the month-end summary report.

Alteryx analogy: a usage ledger. Every model call adds a row to a
table (an Output Data tool appending to a file). A Formula tool works
out the cost of each row, and a Summarize tool groups by day, task or
model and sums the cost.

Why track this from day one:
    - A RAG answer is many calls, not one: embedding chunks, embedding
      the question, the answer itself, and an agent may call the model
      several times per question. Costs grow quietly with usage.
    - A cost you never recorded can't be explained later. Recording
      every call from the first prototype costs almost nothing, and
      adding it after a surprise bill means you have no history.
    - The totals answer the questions a budget holder asks: which task
      costs most, which model, and whether spending is rising day by day.
    - A budget check turns "we think it's cheap" into a number you can
      act on, before the month's spend is gone.

A record is a dictionary with exactly these keys:
    {"day": "2026-12-01", "task": "answer", "model": "example-small",
     "input_tokens": 1000, "output_tokens": 200}

Prices are passed in, never written into the code, because they change
and differ by provider. The prices in this module and its tests are
MADE-UP EXAMPLES, chosen to make the arithmetic easy to check. They are
not the real price of any model.
"""


def record_call(
    log: list[dict],
    task: str,
    model: str,
    input_tokens: int,
    output_tokens: int,
    day: str,
) -> None:
    """Append one record of a model call to `log`.

    Arguments:
        log            the list of records so far. It is changed in
                       place, like writing a journal entry; nothing is
                       returned.
        task           what the call was for, e.g. "answer" or "embed".
        model          the model's name, e.g. "example-small".
        input_tokens   tokens the model read (the prompt).
        output_tokens  tokens the model wrote (the reply). 0 is allowed,
                       e.g. an embedding call produces no text.
        day            the date of the call, as "YYYY-MM-DD".

    Rules:
        - Append one dictionary with exactly the five keys "day",
          "task", "model", "input_tokens" and "output_tokens".
        - An empty task, or one of only spaces, raises ValueError.
        - A negative input_tokens or output_tokens raises ValueError.
          0 is fine.
        - day must be exactly "YYYY-MM-DD" (4 digits, dash, 2 digits,
          dash, 2 digits) AND a real date. "2026-02-30", "17-12-2026",
          "2026/12/17" and "20261217" all raise ValueError.
          Careful: on Python 3.11 and later, date.fromisoformat accepts
          "20261217", so it can't be the only check.
        - Check everything before appending. If any rule fails, the log
          is left unchanged, so it never holds a bad record.

    AS400 analogy: validating every field of a transaction before you
    WRITE it to the journal, so a bad record never gets in.
    """
    raise NotImplementedError("TODO: learner implements this")


def cost_of(record: dict, prices: dict) -> float:
    """Return the cost of one record.

    Arguments:
        record  one record, as made by record_call.
        prices  model name -> {"input": price per million input tokens,
                               "output": price per million output tokens}
                MADE-UP EXAMPLE (not a real price):
                    {"example-small": {"input": 0.50, "output": 1.50}}

    Rules:
        - cost = input_tokens  * input price  / 1,000,000
               + output_tokens * output price / 1,000,000
          Example: 1,000 input and 200 output tokens on "example-small"
          cost 0.0005 + 0.0003 = 0.0008.
        - Don't round here. Rounding is done once, on the totals.
        - A model that isn't in prices raises KeyError, and the message
          names the model, e.g. "no price for model 'example-huge'".

    Alteryx analogy: a Formula tool that looks up the rate in a price
    table (a Find Replace or Join on model name) and multiplies.
    """
    raise NotImplementedError("TODO: learner implements this")


def total_by(log: list[dict], prices: dict, key: str) -> dict[str, float]:
    """Add up the cost of every record, grouped by "day", "task" or "model".

    Arguments:
        log     the list of records.
        prices  as for cost_of.
        key     "day", "task" or "model".

    Rules:
        - Return a dictionary: group value -> total cost, e.g. by "task":
              {"answer": 0.0143, "embed": 0.002}
        - Each total is rounded to 6 decimal places with round(x, 6).
          Adding many small floats gives results like
          0.30000000000000004; rounding gives 0.3.
        - Any other key (e.g. "week") raises ValueError, even if the log
          is empty. Check it first.
        - An empty log gives {}.
        - An unknown model raises KeyError (from cost_of).

    Alteryx analogy: a Summarize tool, Group By on one field, Sum of
    cost. AS400 analogy: a query over the journal with a level break on
    one field, printing a subtotal per value.
    """
    raise NotImplementedError("TODO: learner implements this")


def check_budget(log: list[dict], prices: dict, budget: float) -> dict:
    """Compare what the log has cost with a budget.

    Arguments:
        log     the list of records.
        prices  as for cost_of.
        budget  the most you mean to spend, in the same currency as
                the prices.

    Rules:
        - Return a dictionary with three keys:
              "spent"        total cost of every record, rounded to 6
                             decimal places
              "remaining"    budget - spent, rounded to 6 decimal
                             places. Negative when over budget.
              "over_budget"  True only if spent is strictly greater
                             than budget. Spending exactly the budget
                             is not over it.
        - An empty log has spent 0.0, remaining equal to the budget,
          and over_budget False.
        - An unknown model raises KeyError (from cost_of).

    AS400 analogy: checking a department's charge-back total against its
    allocation at month end. Alteryx analogy: a Filter tool on
    [Spent] > [Budget] that sends the over-budget rows to an alert.
    """
    raise NotImplementedError("TODO: learner implements this")
