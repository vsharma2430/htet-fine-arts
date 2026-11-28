"""Read question-paper PDFs and extract their text and metadata."""

from __future__ import annotations

from pathlib import Path
import re

try:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError
except ImportError as error:
    raise SystemExit(
        "Missing dependency: install it with `python3 -m pip install -r requirements.txt`."
    ) from error

from ..parser.booklet import parse_booklet
from ..text.cleanup import (
    _PAGE_HEAD_RE,
    _PAGE_LEVEL_RE,
    _PAGE_MARK_RE,
    collapse_overstrike,
)

def read_question_pages(reader: PdfReader) -> str:
    """Concatenate the text of all pages that carry the '[ n / A ]' header."""
    chunks: list[str] = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if "FOR ROUGH WORK" in text or not _PAGE_HEAD_RE.search(text[:120]):
            continue
        text = collapse_overstrike(text)
        lines = [
            ln for ln in text.splitlines()
            if not _PAGE_MARK_RE.match(ln) and not _PAGE_LEVEL_RE.match(ln)
        ]
        chunks.append("\n".join(lines))
    return "\n".join(chunks)


def read_meta(reader: PdfReader, pdf_path: Path) -> dict:
    first = (reader.pages[0].extract_text() or "") if reader.pages else ""
    first = collapse_overstrike(first)

    def grab(pattern: str) -> str | None:
        m = re.search(pattern, first)
        return m.group(1) if m else None

    meta = {
        "source_file": pdf_path.name,
        "subject_code": grab(r"Sub\.?\s*Code\s*No\.?\s*[\u2013-]\s*(\d+)"),
        "level": grab(r"Level\s*[\u2013-]\s*(\d+)"),
        "set": grab(r"SET\s*[\u2013-]\s*([A-Z])"),
        "year": grab(r"Exam\.?,?\s*(\d{4})"),
        "subject": grab(r"Exam\.?,?\s*\d{4}\s*\n\s*([A-Z][A-Z &]+?)\s*\n"),
    }
    m = re.match(r"(\d{4})-(\d+)-([A-Za-z])", pdf_path.stem)  # e.g. 2024-3-A
    if m:
        meta["year"] = meta["year"] or m.group(1)
        meta["level"] = meta["level"] or m.group(2)
        meta["set"] = meta["set"] or m.group(3).upper()
    return meta

def parse_pdf(pdf_path: Path) -> tuple[dict, list[str]]:
    reader = PdfReader(pdf_path)
    if reader.is_encrypted:
        raise PdfReadError("encrypted PDF")
    questions, warnings = parse_booklet(read_question_pages(reader))
    data = read_meta(reader, pdf_path)
    data["total_questions"] = len(questions)
    data["questions"] = questions
    return data, warnings
