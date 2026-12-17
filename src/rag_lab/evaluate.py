"""Measure how well retrieval finds the right passage.

You write a small set of test questions, each with the place in the
documents where the answer really is. evaluate() asks the retriever
every question and scores how often, and how high up, the right place
appears in the results:

    data/eval/questions.json  ->  load_questions  ->  list of questions
    each question  ->  search_fn  ->  result labels, best first
    result labels  ->  hit_at_k, reciprocal_rank  ->  scores
    all scores     ->  evaluate  ->  {"hit_rate", "mrr", "misses"}

Labels: a result label names where a passage came from, in the form
    "<document name> p.<page number>", for example "bcbs239 p.7".
The page number is the one from the "--- page N ---" markers that
rag_lab.download writes, not the number printed on the page itself.
"""


def load_questions(path) -> list[dict]:
    """Read the test questions from a JSON file.

    The file holds a list of items like:
        {"question": "How quickly must risk data be available in a crisis?",
         "expected_source": "bcbs239",
         "expected_page": 7}

    "expected_source" is the document's "name" from data_sources.json,
    and "expected_page" is a whole number (an int) counted from 1.

    Rules:
        - Every item must have all three keys. A missing key raises
          ValueError, and the message names the missing key.
        - Extra keys (for example a "note") are allowed and kept.
        - An empty file, or a file holding an empty list [], raises
          ValueError: there would be nothing to measure.
        - Return the items in the order they appear in the file.

    AS400 analogy: reading a small control file of test cases, where
    every record must have all its fields filled in before the test
    run starts.
    """
    raise NotImplementedError("TODO: learner implements this")


def hit_at_k(retrieved: list[str], expected: str, k: int) -> bool:
    """Return True if `expected` is one of the first k items of `retrieved`.

    "Hit at k" asks a yes/no question: did the right passage make it
    into the top k results? With k = 3: if the right label is 1st, 2nd
    or 3rd, that's a hit; if it's 4th or missing, it's a miss.

    Worked example, expected = "bcbs239 p.7":
        retrieved = ["bcbs239 p.2", "bcbs239 p.7", "bcbs239 p.9"]
        k = 3 -> True  (it's 2nd)
        k = 1 -> False (only the 1st item counts)

    Rules:
        - k smaller than 1 raises ValueError.
        - Labels must match exactly: "bcbs239 p.1" is NOT a match for
          "bcbs239 p.12".
        - k larger than the list is fine: then the whole list counts.
        - An empty `retrieved` list gives False.
        - Don't change the `retrieved` list.

    Alteryx analogy: a Sample tool keeping the first k rows, then a
    Filter tool asking "is the expected label among them?".
    """
    raise NotImplementedError("TODO: learner implements this")


def reciprocal_rank(retrieved: list[str], expected: str) -> float:
    """Return 1 / (position of the first match), or 0.0 if there's no match.

    Positions start at 1, so the score rewards a match near the top:
        1st -> 1/1 = 1.0
        2nd -> 1/2 = 0.5
        3rd -> 1/3 = 0.333...
        not found -> 0.0

    Hit at k only says yes or no. Reciprocal rank also says HOW HIGH
    the right passage was, which matters because the passages at the
    top are the ones the language model relies on most.

    Rules:
        - Use the FIRST position where `expected` appears, even if it
          appears again further down.
        - Labels must match exactly, as in hit_at_k.
        - An empty `retrieved` list gives 0.0.
        - Always return a float (0.0, not 0).

    AS400 analogy: an inquiry screen with a subfile of results. The
    right record on line 1 scores 1.0; if the user has to look down to
    line 4, it scores 0.25.
    """
    raise NotImplementedError("TODO: learner implements this")


def evaluate(questions: list[dict], search_fn, k: int = 3) -> dict:
    """Ask search_fn every question and return the overall scores.

    Arguments:
        questions  items from load_questions.
        search_fn  a function that takes a question (a string) and
                   returns a list of result labels, best first, such as
                   ["bcbs239 p.7", "bcbs239 p.3"]. Tests pass a fake.
        k          how many of the top results count.

    Returns a dictionary with exactly three keys:
        "hit_rate"  the average of hit_at_k over all questions: the
                    share of questions whose right passage was in the
                    top k. 0.0 means never, 1.0 means always.
        "mrr"       "mean reciprocal rank": the average of
                    reciprocal_rank over all questions, using only the
                    top k results. Also between 0.0 and 1.0; higher
                    means the right passage tends to be nearer the top.
        "misses"    the question items (the dictionaries, unchanged and
                    in their original order) whose right passage was
                    NOT in the top k, so you can look at them.

    Worked example, k = 3, three questions:
        question A: right label is 1st -> hit, reciprocal rank 1.0
        question B: right label is 2nd -> hit, reciprocal rank 0.5
        question C: right label absent -> miss, reciprocal rank 0.0
        hit_rate = 2 hits / 3 questions          = 0.667
        mrr      = (1.0 + 0.5 + 0.0) / 3         = 0.5
        misses   = [question C]

    Rules:
        - An empty questions list raises ValueError.
        - Build each question's expected label from its two fields:
          expected_source "bcbs239" and expected_page 7 give
          "bcbs239 p.7".
        - Call search_fn once per question, with item["question"].
        - Only the first k results count for BOTH scores: a right label
          in 4th place with k = 3 is a miss and scores 0.0.
        - k smaller than 1 raises ValueError.
        - Don't change the questions list or its items.

    Alteryx analogy: a batch run of the whole workflow over a test
    file, then a Summarize tool taking the average of two score
    columns, plus a Filter tool's False output for the misses.
    """
    raise NotImplementedError("TODO: learner implements this")
