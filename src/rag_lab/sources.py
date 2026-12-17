"""Keep the source (document and page) with every chunk.

A chunk on its own is just text. Once it's in the vector store, nothing
says which document it came from, or which page. Then an answer can't
point to its source, and nobody can check it. This module carries the
document name and page number with each chunk, from the moment it's cut:

    pages of one document  ->  label_chunks     ->  labelled chunks
    one labelled chunk     ->  format_citation  ->  "example-doc, p. 7"
    retrieved texts        ->  citations_for    ->  one citation per text

A labelled chunk is a dictionary:
    {"text": "Risk data should be accurate.", "source": "example-doc",
     "page": 7, "chunk_index": 12}

Why every answer must point to its source page:
    - Anyone can check it. A reader opens page 7 and confirms the
      answer says what the document says. A model can misread a passage,
      or state something it doesn't contain; the page is how you catch it.
    - Regulated work expects it. A statement about a requirement is
      expected to name the clause and page it comes from. That's data
      lineage, which is what documents such as BCBS 239 ask for.
    - It finds retrieval problems. If answers keep citing the wrong page,
      the fault is in chunking or search, not the model.

AS400 analogy: a key carried alongside a record. When you copy records
from a file into a work file, you keep the original file name and
relative record number (RRN) in each record, so any result can be
CHAINed back to where it came from. Here the "key" is document + page.

Alteryx analogy: keeping the "FileName" field that the Input Data tool
can add ("Output File Name as Field"), and a RecordID, on every row as
it flows through the workflow, so the final output can still say which
file and row each result came from.

The document name used in the examples, "example-doc", is fictional.
"""

from rag_lab.chunker import chunk_text


def label_chunks(doc_name: str, pages: list[str], chunk_size: int,
                 overlap: int) -> list[dict]:
    """Chunk a document page by page, and label every chunk with its source.

    Arguments:
        doc_name    the document's short name, e.g. "example-doc".
                    In real use, the "name" from data_sources.json.
        pages       the document's text, one string per page, as
                    rag_lab.download.pdf_to_text returns it.
        chunk_size  passed to chunk_text unchanged.
        overlap     passed to chunk_text unchanged.

    Rules:
        - Chunk each page separately: call
          chunk_text(page, chunk_size, overlap) once per page. Never join
          the pages first, so a chunk never spans two pages, and every
          chunk has exactly one page number.
        - Pages are numbered from 1: pages[0] is page 1.
        - An empty page, or one of only spaces or newlines (a blank page
          in the PDF), is skipped: chunk_text isn't called for it. It
          still uses up its page number, so later pages keep their real
          numbers.
        - chunk_index counts from 0 across the whole document, not per
          page: the first chunk of page 2 carries on from the last chunk
          of page 1.
        - Each chunk becomes
              {"text": <chunk>, "source": doc_name, "page": <page number>,
               "chunk_index": <index>}
        - An empty doc_name, or one of only spaces, raises ValueError,
          before any chunking.
        - No pages gives [].
        - Errors from chunk_text (for example overlap >= chunk_size) are
          not caught: they reach the caller unchanged.

    Worked example (assuming chunk_text cuts "aaa|bbb" into two chunks):
        label_chunks("example-doc", ["aaa|bbb", "", "ccc"], 10, 2)
        page 1 -> chunks 0 and 1, page 2 is blank (skipped),
        page 3 -> chunk 2:
        [{"text": "aaa", "source": "example-doc", "page": 1, "chunk_index": 0},
         {"text": "bbb", "source": "example-doc", "page": 1, "chunk_index": 1},
         {"text": "ccc", "source": "example-doc", "page": 3, "chunk_index": 2}]

    AS400 analogy: reading a file page by page and writing each piece to
    a work file with the page number and a running sequence number in
    their own fields.
    """
    raise NotImplementedError("TODO: learner implements this")


def format_citation(label: dict) -> str:
    """Return a short citation for one labelled chunk.

    Rules:
        - Return "<source>, p. <page>", e.g.
              format_citation({"text": "...", "source": "example-doc",
                               "page": 7, "chunk_index": 12})
              -> "example-doc, p. 7"
        - Other keys (text, chunk_index, anything else) are ignored.
        - A missing "source" or "page" raises KeyError naming the
          missing key. (Looking the key up with label["page"] already
          does this.)

    AS400 analogy: an edit word or a %CHAR-built string that turns the
    key fields into a reference a person can read on a report.
    """
    raise NotImplementedError("TODO: learner implements this")


def citations_for(texts: list[str], labelled: list[dict]) -> list[str]:
    """Return a citation for each retrieved text.

    Arguments:
        texts     the passages search returned, best first.
        labelled  every labelled chunk, as label_chunks made them.

    Rules:
        - One citation per text, in the same order as texts.
        - For each text, find the FIRST labelled chunk whose "text" is
          exactly the same (same characters, spaces and capitals) and
          return format_citation of it.
        - If no labelled chunk matches, return "unknown source" for that
          text, rather than raising an error or guessing.
        - No texts gives [].

    Worked example:
        labelled: "Risk data should be accurate."  example-doc p. 7
                  "Reports go to the board."       example-doc p. 9
        texts:    ["Reports go to the board.", "Something else."]
        result:   ["example-doc, p. 9", "unknown source"]

    Why the FIRST match: two pages can hold the same sentence (a repeated
    heading, a footer). Taking the first one gives the same answer every
    time.

    Alteryx analogy: a Join of the retrieved texts to the labelled
    chunks on the text field, keeping the first match per text (Unique
    tool), with unmatched texts going through as "unknown source", and
    the original order restored with a RecordID and Sort.
    AS400 analogy: a CHAIN by key, with %FOUND off giving "unknown".
    """
    raise NotImplementedError("TODO: learner implements this")
