"""Get a reply from a language model in a fixed shape (JSON), and check it.

Sometimes free text isn't enough: the program needs fields it can use,
such as {"answer": "...", "page": 7, "confident": true}. You ask the
model for JSON, but you can't trust it to send exactly that:

    - It wraps the JSON in ```json ... ``` fences, or adds chatty prose
      ("Sure! Here is the JSON you asked for: ...").
    - It leaves out a field, or names it differently.
    - It sends the wrong type: "7" (text) instead of 7, or true where a
      number was expected.
    - Now and then the JSON itself is broken: a missing quote, a
      trailing comma, single quotes instead of double.

A model predicts likely text; it doesn't follow a record layout the way
a program does. So every reply is checked before it's used:

    reply text      ->  parse_json_reply  ->  dict (or ValueError)
    dict + schema   ->  validate_fields   ->  list of problems ([] = valid)
    prompt + llm    ->  get_structured    ->  checked dict, retrying with
                                              the problems if needed

AS400 analogy: field validation on an input screen. A display file
with VALUES, RANGE and CHECK keywords doesn't let bad data into the
program; it sends the operator back with an error message on the
field, and they key it again. get_structured does the same with the
model: it sends the list of problems back, and asks for another try.

Alteryx analogy: a reject file. Rows that fail a Filter or Test tool go
down the F (false) path to a reject output, with a reason column,
instead of flowing on into the report.

Why send the problems back to the model? A model is far more likely to
fix a reply when it's told exactly what was wrong ("missing key
'page'") than when it's simply asked again. It's the difference
between an error message on the field and a screen that just beeps.
"""


def parse_json_reply(text: str) -> dict:
    """Find the first JSON object in a model's reply, and return it as a dict.

    Arguments:
        text  the model's whole reply. It may be just the JSON, or the
              JSON inside ```json ... ``` fences, or the JSON with prose
              before and after it.

    Rules:
        - The object starts at the first "{" in the text. Read one
          complete JSON object from there and return it. Anything after
          the object (a closing fence, more prose, a second object) is
          ignored.
        - Braces inside strings must not confuse it: in
              {"note": "use } with care", "page": 3}
          the object ends at the last "}", not the one inside the text.
          So don't search for the next "}" by hand.
          (Hint: json.JSONDecoder().raw_decode(text, start) reads one
          JSON value starting at position `start` and tells you where
          it ended.)
        - No "{" at all (including an empty reply, or a reply that is a
          JSON list like [1, 2]) raises ValueError whose message
          contains "no JSON object".
        - A "{" that doesn't start valid JSON raises ValueError whose
          message contains "invalid JSON", for example
              {'answer': 'yes'}     (single quotes aren't JSON)
              {"answer": "yes",     (never finished)
          Note: json's own error, JSONDecodeError, is already a kind of
          ValueError, but its message is technical. Catch it and raise
          your own, clearer one.

    AS400 analogy: reading a record from a flat file whose layout you
    don't trust, and rejecting it with a clear message if it can't be
    mapped onto the data structure.
    """
    raise NotImplementedError("TODO: learner implements this")


def validate_fields(data: dict, schema: dict[str, type]) -> list[str]:
    """Check `data` against `schema`, and return a list of problems.

    Arguments:
        data    the parsed reply.
        schema  field name -> the Python type it must have, e.g.
                    {"answer": str, "page": int, "confident": bool}

    Rules:
        - Check the schema's fields in the schema's order. For each one,
          at most one problem:
              missing:     "missing key 'page'"
              wrong type:  "'page' should be int, got str"
          (type(value).__name__ gives "str", "int", "NoneType", ...)
        - Use isinstance to check the type, with one exception: a bool
          does NOT count as an int. In Python, isinstance(True, int) is
          True (True behaves like 1), but a model sending true where a
          page number was expected is a mistake.
          So for an int field, True gives "'page' should be int, got bool".
        - Keys in data that aren't in the schema are allowed, and not
          reported.
        - Return [] when there are no problems: that means valid.

    Alteryx analogy: a Test tool, or a Filter per rule, that writes a
    reason for every failing check into the reject output.
    """
    raise NotImplementedError("TODO: learner implements this")


def get_structured(prompt: str, llm, schema: dict[str, type],
                   max_retries: int = 2) -> dict:
    """Ask llm for JSON matching `schema`, retrying with the problems.

    Arguments:
        prompt       the instructions for the model, including the JSON
                     shape you want.
        llm          any function that takes one prompt string and
                     returns the model's reply as a string. Tests pass a
                     scripted fake, so no API or key is needed.
        schema       as for validate_fields.
        max_retries  how many extra calls are allowed after the first.
                     The most calls in total is 1 + max_retries.

    One attempt:
        1. Call llm with the prompt for this attempt.
        2. parse_json_reply the reply. If it raises ValueError, the
           problems for this attempt are [the error's message].
        3. Otherwise the problems are validate_fields(data, schema).
        4. No problems: return the data.

    Rules:
        - The first call gets `prompt` exactly as given.
        - A retry's prompt is the ORIGINAL prompt, then a blank line,
          then the problems from the latest attempt, one per line,
          starting with "- ":
              <prompt>

              Your last reply had these problems:
              - missing key 'page'
              Reply again with only the JSON object.
          Only the latest problems, not every earlier one, so the
          prompt doesn't keep growing.
        - When an attempt fails and no retries are left, raise
          ValueError whose message includes every one of the latest
          problems.
        - max_retries of 0 means one call only. A negative max_retries
          raises ValueError before llm is called.

    AS400 analogy: the screen loop. EXFMT the screen, validate, and if
    anything is wrong, show it again with the error messages, up to a
    limit, then give up with a clear message rather than loop forever.
    """
    raise NotImplementedError("TODO: learner implements this")
