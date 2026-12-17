"""Re-ranking: take a second, closer look at the passages the retriever found.

    question  ->  retriever.search(k=10)  ->  10 candidate passages
    question + candidates  ->  rerank      ->  the same passages, best first
    re-ranked passages     ->  diversify   ->  near-duplicates removed
    first few passages     ->  the answer step's prompt

Why look twice?
    The first retrieval has to be fast, because it searches every chunk
    of every document. So it compares embeddings that were worked out
    separately: the question's vector and each chunk's vector. The
    question and the passage are never looked at together. That's good
    for finding a short list of likely passages, but its order is rough.
    A passage that names the exact terms of the question can sit at
    position 6 behind passages that are only about the same topic.

    A second look can afford to be slower, because it only checks the
    short list (say 10 passages, not 10,000). It looks at the question
    and each passage *together* and gives a new score. Then it sorts
    again. The first search decides *which* passages are candidates;
    the second decides their *order*.

    In real projects the second look is often a "cross-encoder" model.
    Here it's a simple word-overlap score (overlap_score), so you can
    work every number out by hand and the tests need no model.

    AS400 analogy: the first search is a fast READ by a keyed access
    path that gets a few candidate records. The re-rank is a second
    sort on that small result set, by a value you calculate for each
    record, like an SQL ORDER BY on a computed column.

    Alteryx analogy: after the search tool, a Formula tool works out a
    new score for each row, and a second Sort tool sorts by it.

Why remove near-duplicates?
    Only a few passages fit in the language model's prompt, and every
    word in it costs time and money. Near-duplicate passages are common.
    The chunker's overlap repeats text between neighbouring chunks, and
    a regulation repeats the same wording in its summary and its main
    text. Say 3 passages fit, about 150 words each, and two of them are
    almost the same. Then about 150 of the 450 words, one third of the
    space, say nothing new, and a passage that would have added
    something is left out.

    AS400 analogy: SELECT DISTINCT, but with tolerance. Records that are
    *almost* equal also count as duplicates.

    Alteryx analogy: the Unique tool, which keeps the first record of
    each group of duplicates. The Unique tool only drops *exact*
    duplicates. diversify also drops passages that are similar enough.

What is a word here?
    A run of letters and digits, compared lower-cased. Everything else
    (spaces and punctuation such as , . ? ! - ' ") separates words and
    is ignored. This is the same rule as keyword_score in rag_lab.hybrid.
"""


def overlap_score(query: str, passage: str) -> float:
    """Return how much two texts share their words, from 0.0 to 1.0.

    The score is the Jaccard similarity of the two sets of words:

        (number of distinct words in BOTH texts)
        / (number of distinct words in EITHER text)

    "Distinct" means each word counts once, however often it appears.
    1.0 means the two texts use exactly the same words, and 0.0 means
    they have no word in common.

    Worked examples:
        query   "risk data quality"
                ->  {risk, data, quality}
        passage "Risk data must be accurate."
                ->  {risk, data, must, be, accurate}
            in both:   {risk, data}                               = 2
            in either: {risk, data, quality, must, be, accurate}  = 6
            score = 2 / 6 = 0.333

        "Risk data."  and  "risk, DATA"
            both give {risk, data}, so the score = 2 / 2 = 1.0

        "risk data"  and  "board approval"
            nothing in common, so the score = 0 / 4 = 0.0

    Rules:
        - Returns a float from 0.0 to 1.0.
        - The order of the two texts doesn't matter:
          overlap_score(a, b) == overlap_score(b, a).
        - If either text has no words (empty, only spaces, or only
          punctuation), return 0.0. Check this before you divide, so
          you never divide by zero.
    """
    raise NotImplementedError("TODO: learner implements this")


def rerank(query: str, passages: list[str], top_n: int | None = None) -> list[str]:
    """Return passages sorted by overlap_score with query, best first.

    Arguments:
        query     the question, in plain words.
        passages  the retriever's candidate passages, in the retriever's
                  order.
        top_n     how many passages to return. None (the default)
                  returns all of them.

    Worked example:
        query "risk data accuracy"  ->  {risk, data, accuracy}

        position  passage                         score
        0         "Governance of the board."      0 / 7 = 0.0
        1         "Risk data accuracy matters."   3 / 4 = 0.75
        2         "Risk reporting."               1 / 4 = 0.25

        rerank(...)           ->  [passage 1, passage 2, passage 0]
        rerank(..., top_n=2)  ->  [passage 1, passage 2]

    Rules:
        - Best score first.
        - Ties keep their original order. With query "risk", the
          passages "risk data" and "data risk" both score 0.5, so
          whichever came first in passages stays first. This keeps the
          retriever's opinion as the tie-breaker.
        - top_n None returns all the passages. Otherwise return the
          first top_n. If top_n is larger than the number of passages,
          return them all, without an error.
        - top_n smaller than 1 raises ValueError. Check this first.
        - An empty passages list gives an empty list.
        - The passages list you were given must not be changed. Return
          a new list. (list.sort() changes a list in place; sorted()
          makes a new one.)
    """
    raise NotImplementedError("TODO: learner implements this")


def diversify(passages: list[str], max_similarity: float = 0.8) -> list[str]:
    """Return passages with near-duplicates removed, in their original order.

    Walk the passages in order. Keep a passage only if its overlap_score
    with EVERY passage kept so far is below max_similarity. Otherwise
    drop it. The first passage is always kept. So if passages are
    already sorted best first (for example by rerank), the best copy of
    each group of near-duplicates is the one that stays.

    Worked example, with max_similarity 0.8:

        position  passage                                   words
        0         "Banks must report risk data."            {banks, must, report, risk, data}
        1         "Banks must report risk data!"            the same 5 words
        2         "Banks must report risk data quickly."    the same 5 + {quickly}
        3         "Boards approve the risk framework."      {boards, approve, the, risk, framework}

        0: nothing kept yet                -> keep
        1: score with 0 = 5 / 5 = 1.0      -> 1.0 >= 0.8, drop
        2: score with 0 = 5 / 6 = 0.833    -> 0.833 >= 0.8, drop
        3: score with 0 = 1 / 9 = 0.111    -> keep

        result: [passage 0, passage 3]

        With max_similarity 0.9, passage 2 (0.833) is kept as well:
        [passage 0, passage 2, passage 3].

    Rules:
        - Compare with the passages KEPT so far, not with every earlier
          passage. A dropped passage doesn't count.
        - "At least" max_similarity means drop: a score exactly equal to
          max_similarity is dropped.
        - max_similarity must be greater than 0 and at most 1. Anything
          else raises ValueError. Check this first. At 1.0, only passages
          with exactly the same set of words are dropped.
        - A passage with no words scores 0.0 with everything, so it is
          always kept.
        - An empty passages list gives an empty list.
        - The passages list you were given must not be changed. Return
          a new list.
    """
    raise NotImplementedError("TODO: learner implements this")
