"""The command line: run the whole RAG job with one command.

From the project folder:

    python -m rag_lab index                      prepare once
    python -m rag_lab ask "What is BCBS 239?"    answer a question
    python -m rag_lab ask "..." --k 5            use 5 passages instead of 3

    index:  data/processed/*.txt  ->  chunk_text  ->  build_index
    ask:    question  ->  search  ->  answer_question  ->  printed answer

Every function only joins steps you write in other modules. Import those
project modules INSIDE each function (for example
`from rag_lab.retriever import search` as the first line of the body),
not at the top of this file. Two reasons: the command line still starts
when chromadb or sentence-transformers isn't installed, and the tests
can swap in fakes for those steps.

Exit codes (the number a command hands back when it finishes):
    0  it worked
    1  it couldn't do the job, e.g. no index yet, or no documents
    2  the input was wrong, e.g. an empty question
"""

import argparse
import sys  # noqa: F401  (sys.stderr, for the error messages)
from pathlib import Path

# Settings, kept in one place. Tests point PROCESSED_DIR at a temporary folder.
PROCESSED_DIR = Path("data/processed")   # where rag_lab.download writes the .txt files
CHUNK_SIZE = 500                         # characters per chunk, for chunk_text
OVERLAP = 100                            # characters repeated between chunks

# The language model "ask" uses: a function that takes one prompt string
# and returns the reply string (the llm contract in rag_lab.answer).
# There's no model connection in this project yet, so it starts as None.
# Set it once you've connected a model; tests set it to a fake.
LLM = None


def build_parser() -> argparse.ArgumentParser:
    """Return an argparse.ArgumentParser for the two subcommands.

    Subcommands:
        index   no arguments. Reads data/processed/*.txt, chunks, embeds
                and stores them.
        ask     one positional argument, the question, and an option
                --k: how many passages to retrieve (a whole number,
                default 3).

    Rules:
        - The program name shown in the help is "rag_lab".
        - After parse_args, the chosen subcommand is in the attribute
          `command` ("index" or "ask"). For ask, the question is in
          `question` and the option in `k`, already an int.
        - A subcommand is required: no subcommand at all is a usage
          error, which argparse reports itself by exiting with code 2.
        - Give each subcommand and argument a short help text, so
          `python -m rag_lab --help` and `python -m rag_lab ask --help`
          explain themselves.
    """
    raise NotImplementedError("TODO: learner implements this")


def run_index(embed_fn=None) -> int:
    """Chunk every processed document and store the chunks in the index.

    Arguments:
        embed_fn  passed on unchanged to build_index. None means the real
                  model; tests pass a fake.

    Rules:
        - Read every file matching PROCESSED_DIR/*.txt, sorted by file
          name, as UTF-8 text. Other files are ignored.
        - If there are no .txt files, print a clear message to standard
          error (sys.stderr) telling the user to run
          `python -m rag_lab.download` first, and return 1. Don't call
          build_index.
        - Cut each file's text with
          rag_lab.chunker.chunk_text(text, CHUNK_SIZE, OVERLAP), and put
          all the chunks into one list, in file order.
        - Call rag_lab.retriever.build_index(chunks, embed_fn=embed_fn)
          once, with that whole list.
        - Print one line to standard output saying how many chunks were
          stored from how many files, e.g. "Indexed 42 chunks from 1
          files.", and return 0.
    """
    raise NotImplementedError("TODO: learner implements this")


def run_ask(question: str, k: int, search_fn, llm) -> int:
    """Answer one question and print the answer with its sources.

    Arguments:
        question   the user's question.
        k          how many passages to retrieve.
        search_fn  works like rag_lab.retriever.search: called as
                   search_fn(question, k=k), returns a list of passages,
                   closest first, and raises LookupError when no index
                   has been built. Tests pass a fake.
        llm        the language model, passed on to answer_question.

    Rules:
        - An empty question, or one of only spaces: print a clear
          message to standard error saying a question is needed, and
          return 2. Don't call search_fn or llm.
        - k smaller than 1: print a clear message to standard error and
          return 2. Don't call search_fn or llm.
        - Call search_fn(question, k=k) once to get the passages.
        - If search_fn raises LookupError (no index yet): print a
          friendly message to standard error that tells the user to run
          `python -m rag_lab index` first, and return 1. Don't call llm.
        - Otherwise get the answer from
          rag_lab.answer.answer_question(question, passages, llm),
          print it to standard output, and return 0.
        - No traceback for any of the cases above: catch the error,
          print the message, return the number.
    """
    raise NotImplementedError("TODO: learner implements this")


def main(argv=None) -> int:
    """Read the command line, run the chosen subcommand, return its exit code.

    Arguments:
        argv  the command-line words after the program name, e.g.
              ["ask", "What is BCBS 239?", "--k", "5"]. None means the
              real command line (sys.argv[1:]); argparse does that for
              you when it is given None. Tests pass a list.

    Rules:
        - Parse argv with build_parser().
        - "index": return run_index().
        - "ask": if LLM is None, print a message to standard error
          saying no language model is connected yet (set LLM in
          rag_lab/cli.py), and return 1. Otherwise return
          run_ask(question, k, search_fn=rag_lab.retriever.search,
          llm=LLM), using the parsed question and k.
        - Return whatever number run_index or run_ask returned.
    """
    raise NotImplementedError("TODO: learner implements this")
