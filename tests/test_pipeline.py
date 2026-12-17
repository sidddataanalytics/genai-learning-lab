"""Acceptance test for rag_lab.pipeline: the whole RAG flow, end to end.

Unlike the other test files, nothing here is replaced by a fake except
the two things that would need a real model: embed_fn and llm. The real
chunk_text, embed_texts, build_index, search and answer_question all
run. So these tests turn green only when chunking, embedding, retrieval
and the answer step ALL work, and work together.

No network, no model download, no API key. Chroma writes to a temporary
folder that is deleted afterwards. The whole file is skipped until
chromadb is installed. Until then, and until every step is written,
the tests fail with NotImplementedError.
"""

import pytest

pytest.importorskip("chromadb")

from rag_lab import retriever  # noqa: E402  (must come after the skip check)
from rag_lab.pipeline import ask, build_knowledge_base  # noqa: E402

# Three short texts written for this test, in the style of the public
# BCBS 239 paper. They are 109, 118 and 92 characters long.
TEXTS = [
    "Governance: the board should approve how the bank manages its risk data, "
    "and senior managers own the process.",
    "Accuracy: risk data should be accurate and reconciled with the accounts, "
    "because inaccurate figures mislead the board.",
    "Timeliness: in a crisis, risk reports should be timely and produced within "
    "hours, not weeks.",
]


def topic_counts(texts):
    """Fake embedding: how often each text mentions accuracy, timeliness and
    governance. The last number is a constant, so no vector is all zeros."""
    vectors = []
    for t in texts:
        t = t.lower()
        vectors.append([t.count("accura"), t.count("timel"), t.count("govern"), 0.1])
    return vectors


class ScriptedLLM:
    """A fake model that always gives the same reply, citing passage [1],
    and records every prompt it was given."""

    REPLY = "Risk data must be accurate and reconciled with the accounts [1]."

    def __init__(self):
        self.prompts = []

    def __call__(self, prompt):
        self.prompts.append(prompt)
        return self.REPLY


@pytest.fixture(autouse=True)
def temporary_chroma_dir(tmp_path, monkeypatch):
    """Point Chroma at a fresh empty folder for every test."""
    monkeypatch.setattr(retriever, "CHROMA_DIR", tmp_path / "chroma")


# Proves the whole flow works end to end. With chunk_size 50 and overlap
# 20, each new chunk starts 30 characters after the last, so the texts
# (109, 118 and 92 characters) give 3 + 4 + 3 = 10 chunks. (With no
# overlap it would be 3 + 3 + 2 = 8.) They are stored under their own
# collection name. The accuracy question finds accuracy passages, the
# model is called once with a prompt holding the question and exactly
# k = 2 passages, and the answer comes back with a "Sources:" list
# showing only passage [1], the one it cited.
def test_end_to_end_question_gets_cited_answer():
    stored = build_knowledge_base(
        TEXTS, topic_counts, chunk_size=50, overlap=20, collection_name="e2e"
    )
    assert stored == 10

    llm = ScriptedLLM()
    question = "Why must risk data be accurate?"
    answer = ask(question, topic_counts, llm, k=2, collection_name="e2e")

    # The model was asked once, about this question, with k = 2 passages.
    assert len(llm.prompts) == 1
    assert question in llm.prompts[0]
    assert "accurate" in llm.prompts[0]
    assert "[2] " in llm.prompts[0]
    assert "[3] " not in llm.prompts[0]

    # The answer is the model's reply, then the passage it cited, and only that one.
    assert answer.startswith(ScriptedLLM.REPLY)
    assert "\n\nSources:\n[1] " in answer
    sources = answer.split("\n\nSources:\n", 1)[1]
    assert sources.startswith("[1] ")
    assert "accurate" in sources
    assert "[2]" not in sources


# Proves an empty or blank question is refused with ValueError, and the
# model is never called.
@pytest.mark.parametrize("bad", ["", "   "])
def test_empty_question_raises_value_error(bad):
    build_knowledge_base(TEXTS, topic_counts, chunk_size=50, overlap=20)
    llm = ScriptedLLM()

    with pytest.raises(ValueError):
        ask(bad, topic_counts, llm)

    assert llm.prompts == []
