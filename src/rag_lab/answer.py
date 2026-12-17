"""The final RAG step: turn a question and retrieved passages into an
answer that shows its sources.

    question + passages  ->  build_prompt   ->  prompt text
    prompt text          ->  llm            ->  answer text, e.g. "... [2]"
    answer text          ->  format_answer  ->  answer + "Sources" list

answer_question joins the three together. The passages are the strings
that rag_lab.retriever.search returns, closest match first.
"""


def build_prompt(question: str, passages: list[str]) -> str:
    """Write the instructions the language model will read.

    Arguments:
        question   the user's question.
        passages   the retrieved passages, closest match first.

    Rules:
        - Number the passages [1], [2], ... in the order given, each on
          its own line, e.g.
              "[1] first passage\n[2] second passage"
          The numbers let the model say which passage it used.
        - Include the question.
        - Tell the model to answer ONLY from the passages, to cite the
          numbers it used, e.g. "[2]", and to reply exactly
          "not found in the sources" if the passages don't hold the
          answer.
        - An empty question, or one of only spaces, raises ValueError.
        - With no passages the prompt still says so, using the words
          "no source text", so the model has nothing to invent from.
          It still includes the instruction above.
    """
    raise NotImplementedError("TODO: learner implements this")


def format_answer(answer_text: str, passages: list[str]) -> str:
    """Add a "Sources" list of the passages the answer cites.

    Arguments:
        answer_text  what the model replied, e.g. "Yes, it does [2]."
        passages     the same list that went into build_prompt.

    Rules:
        - Find every [n] in answer_text. [1] means passages[0].
        - Ignore numbers with no passage, e.g. [0] or [9] when there
          are only 3 passages.
        - List each cited passage once, in the original passage order
          (by number), not in the order the answer mentions them.
        - The result is answer_text, a blank line, "Sources:", then one
          line per cited passage:
              "Yes, it does [2].\n\nSources:\n[2] second passage"
        - If no valid number is cited, the result is
              answer_text + "\n\nSources: none cited"
    """
    raise NotImplementedError("TODO: learner implements this")


def answer_question(question: str, passages: list[str], llm) -> str:
    """Answer `question` from `passages` and show the sources used.

    Arguments:
        question  the user's question.
        passages  the retrieved passages, closest match first.
        llm       any function that takes one prompt string and returns
                  the model's reply as a string. In real use it would
                  call a language model; tests pass a fake, so no API
                  or key is needed.

    Rules:
        - Call llm exactly once, with build_prompt(question, passages).
        - Return format_answer(<llm's reply>, passages).
        - An empty question raises ValueError (from build_prompt)
          before llm is called.
    """
    raise NotImplementedError("TODO: learner implements this")
