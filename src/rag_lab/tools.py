"""Tools the agent can choose to use.

A "tool" is an ordinary Python function that takes one string and
returns one string. The language model can't do arithmetic reliably or
read your documents by itself, so it asks the agent loop
(rag_lab.agent) to run a tool for it and reads the result.
"""

# Tool names and short descriptions. The agent puts these into the
# first message, so the model knows which tools exist and what each is
# for. (This is only the *description*; the functions themselves are
# passed to run_agent separately.)
TOOLS = {
    "calculator": (
        "Works out simple arithmetic. Input: an expression such as "
        "'(2 + 3) * 4'. Only numbers, + - * / and brackets."
    ),
    "search_documents": (
        "Searches the loaded regulation documents. Input: a question in "
        "plain words. Returns the most relevant passages, numbered."
    ),
}


def calculator(expression: str) -> str:
    """Work out a simple arithmetic expression and return the answer as text.

    Example: calculator("(2 + 3) * 4") returns "20".

    Allowed characters, and nothing else:
        digits 0-9, the decimal point ".", spaces,
        + (add), - (subtract or minus sign), * (multiply), / (divide),
        ( and ) brackets.

    Rules:
        - It must NOT pass the raw input to eval(). eval() runs any
          Python code at all, so text from a model (or a user) such as
          "__import__('os').remove('file')" would be executed. A tool
          that a model controls must only do the one job it promises.
        - "**" (power) is not supported: "9 ** 9 ** 9" uses only
          allowed characters but would take forever to work out.
        - Anything not allowed, an empty expression, a badly formed one
          like "2 +", or dividing by zero raises ValueError with a
          short message saying what was wrong.
        - The answer is Python's str() of the result, so "7 / 2"
          returns "3.5" and "2 + 3" returns "5".

    Hint: Python's built-in ast module can turn the expression into a
    tree of numbers and operators that you check node by node.
    """
    raise NotImplementedError("TODO: learner implements this")


def search_documents(query: str, search_fn) -> str:
    """Search the documents and return the results as one block of text.

    Arguments:
        query      the question, in plain words.
        search_fn  a function that takes the query and returns a list of
                   passages (strings), closest match first. In real use
                   that's rag_lab.retriever.search; tests pass a fake.

    Rules:
        - Call search_fn(query) once.
        - Number the passages and put a blank line between them:
              "[1] first passage\n\n[2] second passage"
          The numbers let the model say which passage it used.
        - If search_fn returns an empty list, return
          "No matching documents found."
    """
    raise NotImplementedError("TODO: learner implements this")
