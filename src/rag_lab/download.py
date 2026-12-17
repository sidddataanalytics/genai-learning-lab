"""Download public documents and turn them into plain text.

This is the very first step of the RAG "prepare once" flow:

    data_sources.json  ->  data/raw/<file>.pdf  ->  data/processed/<name>.txt

Run it from the project folder with:

    python -m rag_lab.download
"""

import json
from pathlib import Path
from urllib.parse import urlparse

import requests
from pypdf import PdfReader

# Folder names, relative to the folder you run the command from
# (the project folder). Kept as constants so they're defined in one place.
SOURCES_FILE = Path("data_sources.json")
RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")

# Every entry in data_sources.json must have these keys.
REQUIRED_KEYS = {"name", "url", "licence_note"}


def load_sources(path=SOURCES_FILE):
    """Read the list of documents to fetch from a JSON file.

    Returns a list of dictionaries, one per document, each with
    "name", "url" and "licence_note". Stops with a clear error if an
    entry is missing one of those keys.
    """
    # Open the file and turn the JSON text into Python lists/dictionaries.
    with open(path, encoding="utf-8") as f:
        sources = json.load(f)

    # Check every entry has the three keys we rely on later.
    for i, source in enumerate(sources):
        missing = REQUIRED_KEYS - source.keys()
        if missing:
            raise ValueError(f"Entry {i} in {path} is missing: {sorted(missing)}")
    return sources


def download_source(source, out_dir=RAW_DIR):
    """Save one document into out_dir (data/raw/ by default).

    The file keeps the name from the end of its URL, for example
    bcbs239.pdf. If that file is already there, nothing is downloaded,
    so running the command twice is safe and quick.
    Returns the path of the saved file.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)  # create the folder if needed

    # Take the last part of the URL path as the file name.
    file_name = Path(urlparse(source["url"]).path).name
    out_path = out_dir / file_name

    # Skip: the file was downloaded on an earlier run.
    if out_path.exists():
        print(f"skip   {out_path} (already downloaded)")
        return out_path

    # Fetch the file. timeout stops it waiting forever;
    # raise_for_status() stops with an error on a bad reply (e.g. 404).
    response = requests.get(
        source["url"],
        timeout=60,
        headers={"User-Agent": "rag-lab-learning-project"},
    )
    response.raise_for_status()

    # Write to a temporary ".part" file first, then rename it. If the
    # program stops half-way, no broken file is left under the real name
    # (which the "skip" check above would otherwise trust next time).
    part_path = out_path.with_name(out_path.name + ".part")
    part_path.write_bytes(response.content)
    part_path.rename(out_path)

    print(f"saved  {out_path}")
    return out_path


def pdf_to_text(pdf_path):
    """Read a PDF and return its text as a list: one string per page.

    Keeping pages separate means later steps can say which page an
    answer came from.
    """
    reader = PdfReader(pdf_path)
    # extract_text() can return None for a page with no text (e.g. an
    # image-only page); "or ''" turns that into an empty string.
    return [(page.extract_text() or "") for page in reader.pages]


def save_clean_text(pages, name, out_dir=PROCESSED_DIR):
    """Tidy the page texts and write them to out_dir/<name>.txt.

    Tidying here is light: trailing spaces are removed and blank lines
    are dropped. Each page starts with a marker line such as
    "--- page 3 ---" so page numbers survive into the text file.
    Returns the path of the written file.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    parts = []
    for number, text in enumerate(pages, start=1):  # pages count from 1
        # Split into lines, strip spaces at the ends, keep non-empty lines.
        lines = [line.strip() for line in text.splitlines()]
        clean = "\n".join(line for line in lines if line)
        parts.append(f"--- page {number} ---\n{clean}")

    out_path = out_dir / f"{name}.txt"
    out_path.write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    print(f"wrote  {out_path} ({len(pages)} pages)")
    return out_path


def main():
    """Run every step for every source listed in data_sources.json."""
    for source in load_sources():
        raw_path = download_source(source)
        # Only PDFs are converted for now; other types are just downloaded.
        if raw_path.suffix.lower() != ".pdf":
            print(f"note   {raw_path} is not a PDF; text step skipped")
            continue
        pages = pdf_to_text(raw_path)
        save_clean_text(pages, source["name"])


# This block runs only when the file is started as a program
# (python -m rag_lab.download), not when another file imports it.
if __name__ == "__main__":
    main()
