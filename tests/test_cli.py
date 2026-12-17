"""Checks for rag_lab.cli: build_parser, run_index, run_ask and main.

No network, no API key and no real model. The steps the command line
joins together (chunk_text, build_index, answer_question) are replaced
by small fakes for each test, and so are search_fn and llm. That way
these tests check only the command line, not the other modules. capsys
is a pytest helper that collects what the code prints, so a test can
check it.

They fail with NotImplementedError until you write the four functions.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from rag_lab import cli


class FakeLLM:
    """A fake model that always gives the same reply and records each prompt."""

    def __init__(self, reply="A fake answer [1]."):
        self.reply = reply
        self.prompts = []

    def __call__(self, prompt):
        self.prompts.append(prompt)
        return self.reply


class FakeSearch:
    """A fake search that returns fixed passages and records each call."""

    def __init__(self, passages=None, error=None):
        self.passages = passages if passages is not None else ["passage one", "passage two"]
        self.error = error
        self.calls = []

    def __call__(self, query, k=3):
        self.calls.append((query, k))
        if self.error:
            raise self.error
        return self.passages


@pytest.fixture
def fake_answer_question(monkeypatch):
    """Replace rag_lab.answer.answer_question with a fake that records its call."""
    calls = []

    def fake(question, passages, llm):
        calls.append((question, passages, llm))
        return "THE ANSWER\n\nSources:\n[1] passage one"

    monkeypatch.setattr("rag_lab.answer.answer_question", fake)
    return calls


@pytest.fixture
def fake_index_steps(monkeypatch, tmp_path):
    """Point PROCESSED_DIR at an empty temporary folder, and replace
    chunk_text and build_index with fakes that record their calls."""
    monkeypatch.setattr(cli, "PROCESSED_DIR", tmp_path)
    record = {"chunk_text": [], "build_index": []}

    def fake_chunk_text(text, chunk_size, overlap):
        record["chunk_text"].append((text, chunk_size, overlap))
        return [text[:3], text[3:]]

    def fake_build_index(chunks, embed_fn=None, collection_name="docs"):
        record["build_index"].append((list(chunks), embed_fn))

    monkeypatch.setattr("rag_lab.chunker.chunk_text", fake_chunk_text)
    monkeypatch.setattr("rag_lab.retriever.build_index", fake_build_index)
    return record


# ---------- build_parser ----------

# Proves "ask" takes the question, and --k defaults to 3.
def test_parser_ask_with_default_k():
    args = cli.build_parser().parse_args(["ask", "What is BCBS 239?"])
    assert args.command == "ask"
    assert args.question == "What is BCBS 239?"
    assert args.k == 3


# Proves --k is read as a whole number, not as text.
def test_parser_ask_reads_k_as_int():
    args = cli.build_parser().parse_args(["ask", "What is BCBS 239?", "--k", "5"])
    assert args.k == 5


# Proves "index" is a subcommand of its own.
def test_parser_index():
    args = cli.build_parser().parse_args(["index"])
    assert args.command == "index"


# Proves running with no subcommand is a usage error (exit code 2).
def test_parser_requires_a_subcommand():
    with pytest.raises(SystemExit) as stopped:
        cli.build_parser().parse_args([])
    assert stopped.value.code == 2


# ---------- run_ask ----------

# Proves the normal path: search once with the question and k, pass the
# passages and llm to answer_question, print its answer, return 0.
def test_ask_prints_answer_and_returns_0(fake_answer_question, capsys):
    search, llm = FakeSearch(), FakeLLM()

    code = cli.run_ask("What is BCBS 239?", 2, search, llm)

    assert code == 0
    assert search.calls == [("What is BCBS 239?", 2)]
    assert fake_answer_question == [("What is BCBS 239?", ["passage one", "passage two"], llm)]
    assert "THE ANSWER" in capsys.readouterr().out


# Proves an empty or blank question prints a message and returns 2,
# without searching or calling the model.
@pytest.mark.parametrize("bad", ["", "   "])
def test_ask_empty_question_returns_2(bad, fake_answer_question, capsys):
    search, llm = FakeSearch(), FakeLLM()

    code = cli.run_ask(bad, 3, search, llm)

    assert code == 2
    assert search.calls == []
    assert fake_answer_question == []
    assert "question" in capsys.readouterr().err.lower()


# Proves k below 1 prints a message and returns 2, without searching.
def test_ask_k_below_one_returns_2(fake_answer_question, capsys):
    search = FakeSearch()

    code = cli.run_ask("What is BCBS 239?", 0, search, FakeLLM())

    assert code == 2
    assert search.calls == []
    assert capsys.readouterr().err.strip() != ""


# Proves searching before "index" was run gives a friendly "run index
# first" message and returns 1, instead of a traceback, and the model
# isn't called.
def test_ask_before_index_returns_1(fake_answer_question, capsys):
    search = FakeSearch(error=LookupError("collection docs not found"))

    code = cli.run_ask("What is BCBS 239?", 3, search, FakeLLM())

    assert code == 1
    assert fake_answer_question == []
    err = capsys.readouterr().err
    assert "index" in err
    assert "Traceback" not in err


# ---------- run_index ----------

# Proves every .txt file is read in name order and chunked with the
# CHUNK_SIZE and OVERLAP settings, other files are ignored, all chunks
# go to build_index in one call with embed_fn passed on, and 0 is returned.
def test_index_chunks_every_txt_file(fake_index_steps, tmp_path):
    (tmp_path / "b.txt").write_text("bbbbbb", encoding="utf-8")
    (tmp_path / "a.txt").write_text("aaaaaa", encoding="utf-8")
    (tmp_path / "notes.md").write_text("not a document", encoding="utf-8")
    fake_embed = object()

    code = cli.run_index(embed_fn=fake_embed)

    assert code == 0
    assert fake_index_steps["chunk_text"] == [
        ("aaaaaa", cli.CHUNK_SIZE, cli.OVERLAP),
        ("bbbbbb", cli.CHUNK_SIZE, cli.OVERLAP),
    ]
    assert fake_index_steps["build_index"] == [(["aaa", "aaa", "bbb", "bbb"], fake_embed)]


# Proves the summary line says how many chunks and files were indexed.
def test_index_reports_counts(fake_index_steps, tmp_path, capsys):
    (tmp_path / "a.txt").write_text("aaaaaa", encoding="utf-8")
    (tmp_path / "b.txt").write_text("bbbbbb", encoding="utf-8")

    cli.run_index()

    out = capsys.readouterr().out
    assert "4 chunks" in out
    assert "2 files" in out


# Proves an empty documents folder prints a message pointing to the
# download step and returns 1, without building an index.
def test_index_with_no_documents_returns_1(fake_index_steps, capsys):
    code = cli.run_index()

    assert code == 1
    assert fake_index_steps["build_index"] == []
    assert "download" in capsys.readouterr().err


# ---------- main ----------

# Proves "index" runs run_index and returns its exit code.
def test_main_index_calls_run_index(monkeypatch):
    calls = []
    monkeypatch.setattr(cli, "run_index", lambda *args, **kwargs: calls.append(True) or 0)

    assert cli.main(["index"]) == 0
    assert calls == [True]


# Proves "ask" passes the question, k, the real search function and LLM
# on to run_ask, and returns run_ask's exit code unchanged.
def test_main_ask_calls_run_ask(monkeypatch):
    from rag_lab import retriever

    calls = []

    def fake_run_ask(question, k, search_fn, llm):
        calls.append((question, k, search_fn, llm))
        return 7

    llm = FakeLLM()
    monkeypatch.setattr(cli, "LLM", llm)
    monkeypatch.setattr(cli, "run_ask", fake_run_ask)

    assert cli.main(["ask", "What is BCBS 239?", "--k", "4"]) == 7
    assert calls == [("What is BCBS 239?", 4, retriever.search, llm)]


# Proves "ask" with no language model connected prints a clear message
# and returns 1, instead of crashing.
def test_main_ask_without_llm_returns_1(monkeypatch, capsys):
    monkeypatch.setattr(cli, "LLM", None)
    monkeypatch.setattr(cli, "run_ask", lambda *args, **kwargs: pytest.fail("run_ask was called"))

    assert cli.main(["ask", "What is BCBS 239?"]) == 1
    assert "language model" in capsys.readouterr().err.lower()


# ---------- python -m rag_lab ----------

# Proves `python -m rag_lab --help` works: __main__.py calls main, and the
# help lists both subcommands.
def test_python_m_rag_lab_help():
    src = Path(__file__).resolve().parents[1] / "src"
    env = {**os.environ, "PYTHONPATH": str(src)}

    done = subprocess.run(
        [sys.executable, "-m", "rag_lab", "--help"],
        capture_output=True, text=True, env=env, timeout=60,
    )

    assert done.returncode == 0, done.stderr
    assert "index" in done.stdout
    assert "ask" in done.stdout
