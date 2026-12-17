"""Conversation memory: keep a long conversation within what a model can read.

    trim_history    drop the oldest turns until the rest fits a budget
    summarise_old   replace the oldest turns with one short summary
    facts_to_text   turn a few remembered facts into lines of text

Why memory needs managing:
    A language model has no memory between calls. Each time, the whole
    conversation is sent again: the system message, every question,
    every answer, every tool result. A model can only read a limited
    amount at once (its "context window"), and every extra word costs
    time and money. A long conversation eventually doesn't fit, so
    something has to go.

    AS400 analogy: a data structure of fixed length passed on a CALL.
    Everything the called program needs must fit in it; anything
    beyond the end is simply not there.

    Alteryx analogy: a Sample tool set to "Last N records" (trimming),
    or a Summarize tool that collapses many detail rows into one total
    row (summarising).

What is lost:
    Trimming drops old turns completely: if the user named their
    preferred document 20 turns ago, the model no longer knows. A
    summary keeps the gist but loses detail and exact wording, and can
    be wrong if the summariser misread something. That's why important
    facts are worth keeping separately and short (facts_to_text).

Messages:
    A message is a dictionary such as {"role": "user", "content": "..."},
    with role "system", "user", "assistant" or "tool", and content as
    text. (The agent's tool-request messages hold a dictionary as their
    content; turn it into text before using these functions.)

A word is a run of characters without whitespace, so content.split()
gives a message's words.
"""


def trim_history(messages: list[dict], max_words: int) -> list[dict]:
    """Keep the most recent messages that fit within max_words words.

    Arguments:
        messages   the conversation, oldest first.
        max_words  the budget: the most words the kept messages may
                   hold in total.

    Rules:
        - max_words smaller than 1 raises ValueError, whatever the
          messages are (check it first).
        - A "leading system message" is messages[0] when its role is
          "system". It is always kept, at the front, and its words
          count toward the total. Only the first message can be the
          leading one: a later system message (for example a summary)
          is treated like any other message.
        - The last message is always kept, even if it alone, or with
          the system message, goes over the budget.
        - Then, going backwards from the second-to-last message, keep
          each message while the total stays within max_words. Stop at
          the first one that doesn't fit: never skip a message to fit
          an older one, so the kept turns are an unbroken stretch of
          the conversation.
        - Messages are kept whole, never cut in half, and in their
          original order.
        - Return a new list. The input list and its messages are not
          changed.
        - An empty list gives an empty list.

    Worked example:
        0 system     "You answer from sources."   4 words
        1 user       "What is BCBS 239?"          4 words
        2 assistant  "A paper on risk data."      5 words
        3 user       "When was it published?"     4 words

        max_words 12:  system 4 + last 4 = 8. Adding message 2 would
                       make 13, over 12: stop.        -> [0, 3]
        max_words 13:  8 + 5 = 13 fits. Adding message 1 would make
                       17: stop.                      -> [0, 2, 3]
        max_words 17:  everything fits (17 words).    -> [0, 1, 2, 3]

        AS400 analogy: like keeping only the newest entries of a
        history log (QHST) that fit in a set size, while the job's
        header record is always kept.
    """
    raise NotImplementedError("TODO: learner implements this")


def summarise_old(messages: list[dict], keep_last: int, summarise_fn) -> list[dict]:
    """Replace all but the newest keep_last messages with one summary message.

    Arguments:
        messages      the conversation, oldest first.
        keep_last     how many of the newest messages to keep word for
                      word (not counting a leading system message).
        summarise_fn  a function that takes a list of messages and
                      returns a short text summary of them. In real use
                      it would ask a language model; tests pass a fake.

    Rules:
        - keep_last smaller than 0 raises ValueError, whatever the
          messages are (check it first).
        - A leading system message (messages[0] with role "system") is
          kept unchanged at the front, and is never summarised.
        - The "older" messages are the ones between the leading system
          message (if any) and the last keep_last messages.
        - If there are no older messages, return a copy of the list
          unchanged, WITHOUT calling summarise_fn.
        - Otherwise call summarise_fn once with the older messages, in
          order, and put ONE message in their place:
              {"role": "system", "content": "Summary: " + <its text>}
        - The result is: the leading system message (if any), the
          summary message, then the last keep_last messages unchanged.
        - Return a new list. The input list and its messages are not
          changed.

    Worked example, keep_last = 2:
        0 system     "You answer from sources."
        1 user       "What is BCBS 239?"
        2 assistant  "A paper on risk data."
        3 user       "When was it published?"
        4 assistant  "In 2013."

        older = messages 1 and 2. summarise_fn([m1, m2]) returns
        "The user asked what BCBS 239 is.", so the result is:
            0 system     "You answer from sources."
            - system     "Summary: The user asked what BCBS 239 is."
            3 user       "When was it published?"
            4 assistant  "In 2013."
        5 messages became 4. With 50 old turns instead of 2, the saving
        is much bigger.

        What is lost: the exact wording of messages 1 and 2. The summary
        is only as good as summarise_fn, and summarising a summary
        later loses more again.

        AS400 analogy: month-end processing that replaces a month of
        detail transactions with one summary record, then purges the
        detail. Alteryx analogy: a Summarize tool on the older rows,
        then a Union with the recent rows.
    """
    raise NotImplementedError("TODO: learner implements this")


def facts_to_text(facts: dict[str, str]) -> str:
    """Turn remembered facts into text, one "key: value" line per fact.

    Why keep facts separately?
        Trimming and summarising lose detail. A few facts that matter
        for the whole conversation, such as which document the user
        cares about, can be kept in a small dictionary and added to
        the system message every time, so they never fall out.

        AS400 analogy: a data area (DTAARA): a small named value that
        any program can read, whatever else has been cleared. Alteryx
        analogy: a small Text Input table of settings, joined onto
        every run.

    Rules:
        - One line per fact: the key, a colon and a space, the value.
        - Lines are sorted by key, in ordinary Python string order
          (so capital letters come before small ones).
        - Lines are joined with "\\n", with no new line at the end.
        - An empty dictionary gives "".

    Worked example:
        facts_to_text({"topic": "risk data", "document": "BCBS 239"})
        -> "document: BCBS 239\\ntopic: risk data"
    """
    raise NotImplementedError("TODO: learner implements this")
