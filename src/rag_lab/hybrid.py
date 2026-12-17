"""Hybrid search: combine exact-word search with meaning-based search.

    question  ->  keyword_search          ->  ranking 1 (passage indexes)
    question  ->  meaning-based search    ->  ranking 2 (passage indexes)
    ranking 1 + ranking 2  ->  reciprocal_rank_fusion  ->  one merged ranking

Why two searches?
    Each one misses things the other finds.

    Meaning-based search (rag_lab.retriever) compares embeddings. It
    finds "combining risk figures" when the passage says "risk data
    aggregation", although they share almost no words. But an embedding
    captures the general topic, not exact strings. A code like
    "BCBS 239", a clause number like "paragraph 32" or an acronym the
    model never learned gets blurred into "something about banking
    rules", so a passage that cites it exactly may not come out on top.

    Exact-word search is the opposite. It finds "BCBS 239" or "32"
    exactly where they appear, but it scores 0 for a passage that says
    the same thing in other words.

    AS400 analogy: exact-word search is like SQL
    `WHERE UPPER(TEXT) LIKE '%BCBS 239%'`: precise, but blind to
    synonyms. Meaning-based search is like a "similar records" lookup
    with no exact key. Hybrid search runs both and merges the two lists.

    Alteryx analogy: run a Filter (Contains) branch and a Find Nearest
    branch on the same input, then Union, Summarize and Sort the two
    outputs into one list.

Passages are referred to by their index in the passages list
(0 = first), so results from the two searches can be matched up.
"""


def keyword_score(query: str, passage: str) -> float:
    """Return the share of the query's distinct words that appear in passage.

    What is a word?
        A run of letters and digits. Everything else (spaces,
        punctuation such as , . ? - ' ") separates words and is
        ignored. Words are compared lower-cased, so "BCBS" matches
        "bcbs". A query word must appear in the passage as a whole
        word: "risk" doesn't match "risky".

    The score:
        (number of distinct query words found in the passage)
        / (number of distinct query words)

        "Distinct" means each different word is counted once, however
        often it is repeated in the query.

    Worked examples:
        query "BCBS 239 principles"  ->  words {bcbs, 239, principles}
        passage "The BCBS 239 paper sets out the rules."
            bcbs: yes   239: yes   principles: no
            score = 2 / 3 = 0.667

        query "Risk, risk data?"  ->  words {risk, data} (2 distinct)
        passage "Risk reports"  ->  risk: yes, data: no
            score = 1 / 2 = 0.5

        query "combining risk figures"
        passage "Risk data aggregation"
            only "risk" matches: score = 1 / 3. A meaning-based search
            would rank this passage much higher.

    Rules:
        - Returns a float from 0.0 to 1.0.
        - A query with no words (empty, spaces or only punctuation)
          returns 0.0. Don't divide by zero.
        - An empty passage returns 0.0.
    """
    raise NotImplementedError("TODO: learner implements this")


def keyword_search(query: str, passages: list[str], k: int = 3) -> list[int]:
    """Return the indexes of the k passages with the best keyword_score.

    Arguments:
        query     the question, in plain words.
        passages  the passages to search, e.g. all the chunks.
        k         the most results to return.

    Worked example:
        query "BCBS 239 accuracy"
        passages:
            0  "Banks need accurate risk data."          score 0 / 3
            1  "BCBS 239 was published in 2013."         score 2 / 3
            2  "BCBS 239 covers accuracy and timeliness." score 3 / 3
            3  "Accuracy matters."                       score 1 / 3
        keyword_search(query, passages, k=3) -> [2, 1, 3]
        Passage 0 is left out: "accurate" is not the word "accuracy".

    Rules:
        - Best score first.
        - Ties keep the original order: of two passages with the same
          score, the one with the smaller index comes first.
        - Passages with score 0 are left out, so the result can be
          shorter than k, or empty.
        - k smaller than 1 raises ValueError.
        - An empty passages list returns [].
        - Use keyword_score for every score.
    """
    raise NotImplementedError("TODO: learner implements this")


def reciprocal_rank_fusion(rankings: list[list[int]], k: int = 60) -> list[int]:
    """Merge several ranked lists of passage indexes into one, best first.

    The method (Reciprocal Rank Fusion, RRF):
        Each passage gets points from every list it appears in:
            points = 1 / (k + rank)
        where rank is its position in that list, starting at 1 for the
        top. Its total is the sum over all the lists. Highest total
        first. A passage missing from a list gets nothing from it.

    Worked example, k = 60:
        keyword ranking  [2, 0, 1]
        meaning ranking  [0, 3, 2]

        passage 0: 1/(60+2) + 1/(60+1) = 0.016129 + 0.016393 = 0.032522
        passage 2: 1/(60+1) + 1/(60+3) = 0.016393 + 0.015873 = 0.032266
        passage 3:            1/(60+2) =                       0.016129
        passage 1: 1/(60+3)            =                       0.015873

        result -> [0, 2, 3, 1]
        Passages 0 and 2 come first because BOTH searches found them.

    What k does:
        k damps the difference between top and lower places. With
        k = 60, rank 1 gives 0.0164 and rank 3 gives 0.0159: nearly the
        same, so agreeing lists matter more than being first in one.
        With k = 0, rank 1 gives 1.0 and rank 3 only 0.33, so the top
        of each single list dominates. 60 is the value commonly used.

    Why merge ranks, not scores?
        The two searches score on different scales. keyword_score runs
        from 0 to 1, higher is better. Cosine distance runs from 0 to 2,
        LOWER is better. Adding them directly is meaningless, and
        converting them to one scale needs choices that are easy to get
        wrong. A rank is always 1, 2, 3 ..., whatever produced it, so
        ranks can be merged with no conversion at all.

        AS400 analogy: two departments each send a sorted report, one
        in amounts, one in percentages. You can't add the columns, but
        you can give points for position in each report and add those,
        like a league table built from several judges' placings.

        Alteryx analogy: a Record ID on each sorted branch (the rank),
        a Formula 1 / (60 + [RecordID]), a Union, a Summarize that sums
        by passage index, then a Sort descending.

    Rules:
        - Return every passage index that appears in any list, once.
        - Highest total first. Ties go to the smaller index.
        - If an index appears more than once in the same list, only its
          first (best) position counts for that list.
        - k smaller than 0 raises ValueError (k = -1 would divide by
          zero at rank 1).
        - An empty rankings list, or lists that are all empty,
          returns [].
    """
    raise NotImplementedError("TODO: learner implements this")
