"""Checks for rag_lab.memory: trim_history, summarise_old, facts_to_text.

No network and no model. FakeSummarise plays the summarising model: it
returns a fixed text and records every list of messages it was given.
The messages are short made-up turns about the public BCBS 239 paper.

They fail with NotImplementedError until you write the three functions.
"""

import copy

import pytest

from rag_lab.memory import facts_to_text, summarise_old, trim_history

SYSTEM = {"role": "system", "content": "You answer from sources."}       # 4 words
ASK_1 = {"role": "user", "content": "What is BCBS 239?"}                 # 4 words
REPLY_1 = {"role": "assistant", "content": "A paper on risk data."}      # 5 words
ASK_2 = {"role": "user", "content": "When was it published?"}            # 4 words
REPLY_2 = {"role": "assistant", "content": "In 2013."}                   # 2 words

CONVERSATION = [SYSTEM, ASK_1, REPLY_1, ASK_2]                           # 17 words


class FakeSummarise:
    """A fake summariser that returns fixed text and records each call."""

    def __init__(self, text="The user asked what BCBS 239 is."):
        self.text = text
        self.calls = []

    def __call__(self, messages):
        self.calls.append(copy.deepcopy(messages))
        return self.text


# ---------- trim_history ----------


# Proves the worked example with a budget of 12: system (4) + last (4) is
# 8, and adding the reply (5) would make 13, so only those two are kept.
def test_trim_keeps_system_and_last_when_budget_is_tight():
    assert trim_history(CONVERSATION, 12) == [SYSTEM, ASK_2]


# Proves a budget of 13 also fits the reply (4 + 4 + 5 = 13, exactly the
# budget), but not the first question.
def test_trim_keeps_newest_that_fit():
    assert trim_history(CONVERSATION, 13) == [SYSTEM, REPLY_1, ASK_2]


# Proves that when everything fits, all messages are kept in order, in a
# new list rather than the same one.
def test_trim_everything_fits():
    result = trim_history(CONVERSATION, 17)
    assert result == CONVERSATION
    assert result is not CONVERSATION


# Proves it works without a system message: the newest messages that fit.
def test_trim_without_system_message():
    messages = [ASK_1, REPLY_1, ASK_2]            # 4, 5 and 4 words
    assert trim_history(messages, 9) == [REPLY_1, ASK_2]


# Proves the last message is always kept, even when it alone is over budget.
def test_trim_always_keeps_last_message():
    long_question = {"role": "user", "content": "one two three four five six seven eight"}
    assert trim_history([ASK_1, long_question], 3) == [long_question]


# Proves the system message and the last message are both kept, even when
# together they go over the budget.
def test_trim_keeps_system_and_last_even_over_budget():
    assert trim_history(CONVERSATION, 1) == [SYSTEM, ASK_2]


# Proves trimming stops at the first message that doesn't fit, instead of
# skipping it to fit an older, shorter one: the 1-word "Hi" is not kept.
def test_trim_stops_at_first_message_that_does_not_fit():
    hi = {"role": "user", "content": "Hi"}
    long_reply = {"role": "assistant", "content": "one two three four five six seven eight nine ten"}
    last = {"role": "user", "content": "Thanks a lot"}
    assert trim_history([hi, long_reply, last], 5) == [last]


# Proves only the first message counts as the leading system message: a
# later system message (here a summary) is dropped like any other turn.
def test_trim_later_system_message_is_not_protected():
    summary = {"role": "system", "content": "Summary: the user asked about BCBS 239 and risk data."}
    assert trim_history([SYSTEM, summary, ASK_2], 8) == [SYSTEM, ASK_2]


# Proves the input list and its messages are left exactly as they were.
def test_trim_does_not_change_input():
    messages = copy.deepcopy(CONVERSATION)
    trim_history(messages, 12)
    assert messages == CONVERSATION


# Proves an empty conversation gives an empty list.
def test_trim_empty_list():
    assert trim_history([], 10) == []


# Proves max_words below 1 is refused with ValueError, even for an empty list.
@pytest.mark.parametrize("messages, bad", [(CONVERSATION, 0), (CONVERSATION, -5), ([], 0)])
def test_trim_rejects_bad_max_words(messages, bad):
    with pytest.raises(ValueError):
        trim_history(messages, bad)


# ---------- summarise_old ----------


# Proves the worked example: with keep_last 2, the two older turns are
# passed to summarise_fn once and replaced by one "Summary: ..." system
# message, placed after the leading system message.
def test_summarise_replaces_older_turns():
    messages = [SYSTEM, ASK_1, REPLY_1, ASK_2, REPLY_2]
    fake = FakeSummarise()

    result = summarise_old(messages, 2, fake)

    assert fake.calls == [[ASK_1, REPLY_1]]
    assert result == [
        SYSTEM,
        {"role": "system", "content": "Summary: The user asked what BCBS 239 is."},
        ASK_2,
        REPLY_2,
    ]


# Proves it works without a leading system message: the summary comes first.
def test_summarise_without_system_message():
    fake = FakeSummarise("Earlier talk.")

    result = summarise_old([ASK_1, REPLY_1, ASK_2], 1, fake)

    assert fake.calls == [[ASK_1, REPLY_1]]
    assert result == [{"role": "system", "content": "Summary: Earlier talk."}, ASK_2]


# Proves keep_last 0 summarises every message except the leading system one.
def test_summarise_keep_last_zero():
    fake = FakeSummarise("All of it.")

    result = summarise_old(CONVERSATION, 0, fake)

    assert fake.calls == [[ASK_1, REPLY_1, ASK_2]]
    assert result == [SYSTEM, {"role": "system", "content": "Summary: All of it."}]


# Proves that when there is nothing older than the last keep_last
# messages, an unchanged copy comes back and summarise_fn isn't called.
@pytest.mark.parametrize("keep_last", [3, 10])
def test_summarise_nothing_to_summarise(keep_last):
    fake = FakeSummarise()

    result = summarise_old(CONVERSATION, keep_last, fake)

    assert result == CONVERSATION
    assert result is not CONVERSATION
    assert fake.calls == []


# Proves a conversation of only a system message, or no messages at all,
# is returned unchanged without calling summarise_fn.
@pytest.mark.parametrize("messages", [[SYSTEM], []])
def test_summarise_system_only_or_empty(messages):
    fake = FakeSummarise()

    assert summarise_old(messages, 0, fake) == messages
    assert fake.calls == []


# Proves the input list and its messages are left exactly as they were.
def test_summarise_does_not_change_input():
    messages = copy.deepcopy([SYSTEM, ASK_1, REPLY_1, ASK_2, REPLY_2])
    summarise_old(messages, 2, FakeSummarise())
    assert messages == [SYSTEM, ASK_1, REPLY_1, ASK_2, REPLY_2]


# Proves keep_last below 0 is refused with ValueError before anything is
# summarised, even for an empty list.
@pytest.mark.parametrize("messages", [CONVERSATION, []])
def test_summarise_rejects_negative_keep_last(messages):
    fake = FakeSummarise()
    with pytest.raises(ValueError):
        summarise_old(messages, -1, fake)
    assert fake.calls == []


# ---------- facts_to_text ----------


# Proves facts become "key: value" lines, sorted by key.
def test_facts_sorted_lines():
    facts = {"topic": "risk data", "document": "BCBS 239"}
    assert facts_to_text(facts) == "document: BCBS 239\ntopic: risk data"


# Proves a single fact gives one line with no new line at the end.
def test_facts_single_line():
    assert facts_to_text({"document": "BCBS 239"}) == "document: BCBS 239"


# Proves an empty dictionary gives an empty string.
def test_facts_empty():
    assert facts_to_text({}) == ""


# Proves sorting uses ordinary Python string order, so capital letters
# come before small ones.
def test_facts_use_ordinary_string_order():
    assert facts_to_text({"b": "2", "a": "1", "C": "3"}) == "C: 3\na: 1\nb: 2"
