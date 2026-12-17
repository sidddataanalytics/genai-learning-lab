"""Checks for rag_lab.structured: parse_json_reply, validate_fields,
get_structured.

No real model is used. ScriptedLLM plays the model's part by giving a
prepared list of replies, one per call, and records every prompt it was
given. No network, no API key.

They fail with NotImplementedError until you write the three functions.
"""

import pytest

from rag_lab.structured import get_structured, parse_json_reply, validate_fields


class ScriptedLLM:
    """A fake model that replies from a script and records each prompt."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.prompts = []

    def __call__(self, prompt):
        self.prompts.append(prompt)
        if not self.replies:
            raise AssertionError("llm was called more times than scripted")
        return self.replies.pop(0)


SCHEMA = {"answer": str, "page": int, "confident": bool}
PROMPT = 'Answer as JSON: {"answer": text, "page": number, "confident": true/false}'
GOOD = '{"answer": "Within the agreed time", "page": 7, "confident": true}'
GOOD_DATA = {"answer": "Within the agreed time", "page": 7, "confident": True}
MISSING_PAGE = '{"answer": "Within the agreed time", "confident": true}'
PAGE_AS_TEXT = '{"answer": "Within the agreed time", "page": "7", "confident": true}'


# ---------- parse_json_reply ----------

# Proves a reply that is just the JSON object comes back as a dict.
def test_parse_plain_object():
    assert parse_json_reply(GOOD) == GOOD_DATA


# Proves ```json fences around the object are ignored.
def test_parse_fenced_object():
    reply = "```json\n" + GOOD + "\n```"
    assert parse_json_reply(reply) == GOOD_DATA


# Proves chatty prose before and after the object is ignored.
def test_parse_object_inside_prose():
    reply = "Sure! Here is the JSON you asked for:\n" + GOOD + "\nHope that helps."
    assert parse_json_reply(reply) == GOOD_DATA


# Proves only the first object is returned when there are two.
def test_parse_takes_first_object():
    reply = '{"page": 1} and also {"page": 2}'
    assert parse_json_reply(reply) == {"page": 1}


# Proves braces inside a string, and a nested object, don't cut the
# object short.
def test_parse_braces_inside_strings_and_nesting():
    reply = 'Result: {"note": "use } with care", "where": {"page": 3}} done'
    assert parse_json_reply(reply) == {"note": "use } with care", "where": {"page": 3}}


# Proves a reply with no JSON object (empty, plain prose, or a JSON list)
# raises ValueError saying "no JSON object".
@pytest.mark.parametrize("reply", ["", "I could not find that.", "[1, 2]"])
def test_parse_no_object(reply):
    with pytest.raises(ValueError, match="no JSON object"):
        parse_json_reply(reply)


# Proves broken JSON (single quotes, never finished) raises ValueError
# with its own clear message, "invalid JSON", not json's technical one.
@pytest.mark.parametrize("reply", ["{'answer': 'yes'}", '{"answer": "yes",'])
def test_parse_invalid_json(reply):
    with pytest.raises(ValueError, match="invalid JSON"):
        parse_json_reply(reply)


# ---------- validate_fields ----------

# Proves a reply with every field of the right type has no problems.
def test_validate_valid_data():
    assert validate_fields(GOOD_DATA, SCHEMA) == []


# Proves extra keys not in the schema are allowed and not reported.
def test_validate_allows_extra_keys():
    data = dict(GOOD_DATA, source="bcbs239")
    assert validate_fields(data, SCHEMA) == []


# Proves a missing key is reported in the exact wording.
def test_validate_missing_key():
    data = {"answer": "Within the agreed time", "confident": True}
    assert validate_fields(data, SCHEMA) == ["missing key 'page'"]


# Proves a wrong type is reported with the expected and actual type names.
def test_validate_wrong_type():
    data = dict(GOOD_DATA, page="7")
    assert validate_fields(data, SCHEMA) == ["'page' should be int, got str"]


# Proves a bool does NOT count as an int, though Python's isinstance says
# it does, while a bool is still fine for a bool field.
def test_validate_bool_is_not_int():
    data = dict(GOOD_DATA, page=True)
    assert validate_fields(data, SCHEMA) == ["'page' should be int, got bool"]


# Proves every problem is listed, in the schema's order, one per field.
def test_validate_lists_all_problems_in_schema_order():
    data = {"confident": "yes", "page": None}
    assert validate_fields(data, SCHEMA) == [
        "missing key 'answer'",
        "'page' should be int, got NoneType",
        "'confident' should be bool, got str",
    ]


# ---------- get_structured ----------

# Proves a good first reply is returned after exactly one call, with the
# prompt passed unchanged.
def test_get_structured_first_reply_good():
    llm = ScriptedLLM([GOOD])
    assert get_structured(PROMPT, llm, SCHEMA) == GOOD_DATA
    assert llm.prompts == [PROMPT]


# Proves a bad reply leads to a second call whose prompt starts with the
# original prompt and includes the problem, and the good reply is returned.
def test_get_structured_retries_with_problems():
    llm = ScriptedLLM([MISSING_PAGE, GOOD])
    assert get_structured(PROMPT, llm, SCHEMA) == GOOD_DATA
    assert len(llm.prompts) == 2
    assert llm.prompts[1].startswith(PROMPT)
    assert "- missing key 'page'" in llm.prompts[1]


# Proves a reply that can't be parsed counts as a problem too, and its
# message is sent back to the model.
def test_get_structured_retries_after_parse_error():
    llm = ScriptedLLM(["Sorry, I can't do JSON today.", GOOD])
    assert get_structured(PROMPT, llm, SCHEMA) == GOOD_DATA
    assert "no JSON object" in llm.prompts[1]


# Proves each retry is built from the original prompt with only the
# latest problems, so earlier problems don't pile up.
def test_get_structured_sends_only_latest_problems():
    llm = ScriptedLLM([MISSING_PAGE, PAGE_AS_TEXT, GOOD])
    assert get_structured(PROMPT, llm, SCHEMA) == GOOD_DATA
    third = llm.prompts[2]
    assert third.startswith(PROMPT)
    assert "'page' should be int, got str" in third
    assert "missing key 'page'" not in third


# Proves that with max_retries=2 there are at most 3 calls, then a
# ValueError that names the last problem.
def test_get_structured_gives_up_after_retries():
    llm = ScriptedLLM([MISSING_PAGE, MISSING_PAGE, PAGE_AS_TEXT])
    with pytest.raises(ValueError, match="'page' should be int, got str"):
        get_structured(PROMPT, llm, SCHEMA, max_retries=2)
    assert len(llm.prompts) == 3


# Proves max_retries=0 means exactly one call, then give up.
def test_get_structured_no_retries():
    llm = ScriptedLLM([MISSING_PAGE])
    with pytest.raises(ValueError, match="missing key 'page'"):
        get_structured(PROMPT, llm, SCHEMA, max_retries=0)
    assert len(llm.prompts) == 1


# Proves a negative max_retries is refused before the model is called.
def test_get_structured_rejects_negative_retries():
    llm = ScriptedLLM([GOOD])
    with pytest.raises(ValueError):
        get_structured(PROMPT, llm, SCHEMA, max_retries=-1)
    assert llm.prompts == []
