"""Checks for rag_lab.download. None of these use the internet.

pytest's `tmp_path` gives each test its own empty temporary folder,
and `monkeypatch` lets a test swap a real function for a fake one.
"""

import json
from pathlib import Path

import pytest
from pypdf import PdfWriter
from pypdf.generic import (
    DecodedStreamObject,
    DictionaryObject,
    NameObject,
)

from rag_lab import download


def make_pdf(path, page_texts):
    """Build a small PDF with one line of text per page (test helper)."""
    writer = PdfWriter()
    # A built-in PDF font, so no font file is needed.
    font = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
    })
    for text in page_texts:
        page = writer.add_blank_page(width=300, height=200)
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): font}),
        })
        # PDF drawing commands: begin text, pick font, move, show text, end.
        stream = DecodedStreamObject()
        stream.set_data(f"BT /F1 12 Tf 20 100 Td ({text}) Tj ET".encode())
        page[NameObject("/Contents")] = writer._add_object(stream)
    with open(path, "wb") as f:
        writer.write(f)


class FakeResponse:
    """Stands in for the reply requests.get() would return."""

    content = b"%PDF-fake"

    def raise_for_status(self):
        pass  # pretend the server said "200 OK"


def test_load_sources_reads_json(tmp_path):
    path = tmp_path / "sources.json"
    path.write_text(json.dumps([
        {"name": "doc", "url": "https://example.org/doc.pdf", "licence_note": "public"},
    ]))
    sources = download.load_sources(path)
    assert sources[0]["name"] == "doc"


def test_load_sources_rejects_missing_key(tmp_path):
    path = tmp_path / "sources.json"
    path.write_text(json.dumps([{"name": "doc"}]))
    try:
        download.load_sources(path)
    except ValueError as error:
        assert "url" in str(error)
    else:
        raise AssertionError("expected a ValueError")


def test_project_sources_file_is_valid():
    # The real data_sources.json at the project root must load cleanly.
    project_root = Path(__file__).parent.parent  # tests/ -> project folder
    sources = download.load_sources(project_root / "data_sources.json")
    assert any(s["name"] == "bcbs239" for s in sources)


def test_download_saves_file(tmp_path, monkeypatch):
    # Replace requests.get with a fake, so no network is used.
    monkeypatch.setattr(download.requests, "get", lambda *a, **k: FakeResponse())
    source = {"name": "doc", "url": "https://example.org/files/doc.pdf"}

    saved = download.download_source(source, tmp_path)

    assert saved == tmp_path / "doc.pdf"
    assert saved.read_bytes() == b"%PDF-fake"
    assert not (tmp_path / "doc.pdf.part").exists()


def test_download_skips_existing_file(tmp_path, monkeypatch):
    (tmp_path / "doc.pdf").write_bytes(b"%PDF old copy")

    def must_not_be_called(*args, **kwargs):
        raise AssertionError("should not download again")

    monkeypatch.setattr(download.requests, "get", must_not_be_called)
    source = {"name": "doc", "url": "https://example.org/files/doc.pdf"}

    saved = download.download_source(source, tmp_path)

    assert saved.read_bytes() == b"%PDF old copy"  # untouched


class FakeWebPageResponse(FakeResponse):
    """A reply that is a web page, as when a site has moved a PDF."""

    content = b"<!DOCTYPE html><html>The page about the document</html>"


# Proves a web page served for a .pdf URL is refused with a clear error,
# and nothing is saved (so the next run doesn't trust it).
def test_download_refuses_web_page_for_pdf_url(tmp_path, monkeypatch):
    monkeypatch.setattr(download.requests, "get", lambda *a, **k: FakeWebPageResponse())
    source = {"name": "doc", "url": "https://example.org/files/doc.pdf"}

    with pytest.raises(ValueError, match="got a web page, not a PDF"):
        download.download_source(source, tmp_path)

    assert list(tmp_path.iterdir()) == []  # no doc.pdf, no doc.pdf.part


# Proves a bad "PDF" left by an earlier run is downloaded again and replaced.
def test_download_replaces_existing_file_that_is_not_a_pdf(tmp_path, monkeypatch):
    (tmp_path / "doc.pdf").write_bytes(FakeWebPageResponse.content)
    monkeypatch.setattr(download.requests, "get", lambda *a, **k: FakeResponse())
    source = {"name": "doc", "url": "https://example.org/files/doc.pdf"}

    saved = download.download_source(source, tmp_path)

    assert saved.read_bytes() == b"%PDF-fake"


# Proves the %PDF check applies only to URLs ending in .pdf.
def test_download_non_pdf_url_is_not_checked(tmp_path, monkeypatch):
    monkeypatch.setattr(download.requests, "get", lambda *a, **k: FakeWebPageResponse())
    source = {"name": "page", "url": "https://example.org/files/page.html"}

    saved = download.download_source(source, tmp_path)

    assert saved.read_bytes() == FakeWebPageResponse.content


def test_pdf_to_text_returns_one_string_per_page(tmp_path):
    pdf_path = tmp_path / "sample.pdf"
    make_pdf(pdf_path, ["Risk data aggregation", "Governance principles"])

    pages = download.pdf_to_text(pdf_path)

    assert len(pages) == 2
    assert "Risk data aggregation" in pages[0]
    assert "Governance principles" in pages[1]


def test_save_clean_text_writes_pages_with_markers(tmp_path):
    pages = ["  Line one   \n\n\nLine two  ", "Page two text"]

    out_path = download.save_clean_text(pages, "sample", tmp_path)

    assert out_path == tmp_path / "sample.txt"
    assert out_path.read_text() == (
        "--- page 1 ---\nLine one\nLine two\n\n"
        "--- page 2 ---\nPage two text\n"
    )
