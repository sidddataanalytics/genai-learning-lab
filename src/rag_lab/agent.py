"""A minimal agent: a loop in which a language model decides what to do.

Each pass of the loop is one *step*:

    think    the model reads the conversation so far and decides
    act      either it asks for a tool, or it gives the final answer
    observe  the tool's result is added to the conversation
    repeat   until there's a final answer, or the step limit is reached
"""


def run_agent(question: str, llm, tools: dict, max_steps: int = 5) -> str:
    """Answer `question` by letting `llm` choose tools, and return the answer.

    Arguments:
        question   the user's question.
        llm        any function with this contract (see below). In real
                   use it would call a language model; tests pass a
                   scripted fake, so no API or key is needed.
        tools      tool name -> function. Each function takes one string
                   and returns one string, e.g.
                   {"calculator": calculator,
                    "search_documents": lambda q: search_documents(q, search)}
        max_steps  the most times llm may be called.

    The history: a list of dictionaries, one per message.
        It starts with exactly two messages:
            {"role": "system", "content": <text naming every tool in `tools`>}
            {"role": "user",   "content": question}
        The same list grows as the loop runs. Never start a new one.

    The llm contract:
        Input:  the history list.
        Output: a dictionary in one of two shapes:
            {"action": "tool", "name": <tool name>, "input": <string>}
                "please run this tool with this input"
            {"action": "final", "answer": <string>}
                "I'm done; this is the answer"

    One step, in order:
        1. Call llm(history) and get its reply.
        2. If reply["action"] is "final": return reply["answer"].
        3. If reply["action"] is "tool":
           a. Append {"role": "assistant", "content": reply}.
           b. Run the tool, then append the result as
              {"role": "tool", "name": <tool name>, "content": <result string>}.

    Rules:
        - Every tool result is appended to the history, so the model
          sees it on the next step.
        - An unknown tool name doesn't crash. Append a tool message
          whose content starts with "Error: unknown tool" and names the
          tool, so the model can correct itself on the next step.
        - A tool that raises an exception (e.g. calculator("2 +")
          raises ValueError) doesn't crash either. Append a tool
          message whose content starts with "Error:" followed by the
          exception's message.
        - Stop after max_steps calls to llm with no final answer and
          return a message starting with "Stopped:" that says the step
          limit was reached, e.g.
          "Stopped: no final answer after 5 steps."
    """
    raise NotImplementedError("TODO: learner implements this")
