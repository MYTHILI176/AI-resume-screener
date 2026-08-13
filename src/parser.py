"""
parser.py
---------
Extracts raw text from resumes in .pdf, .docx, or .txt format.

This is the first stage of the pipeline:

    Resume -> [Parser] -> Skill Extraction -> Scoring -> Ranking

Design notes
------------
- Each parser function fails loudly with a clear error rather than
  silently returning empty text, so broken files are caught early
  instead of producing misleadingly low scores downstream.
- Text is normalized (whitespace collapsed) so that TF-IDF and
  regex-based skill extraction behave consistently regardless of the
  original file layout.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ParsedResume:
    """Container for a parsed resume."""
    file_path: str
    candidate_name: str
    raw_text: str


class UnsupportedFileTypeError(Exception):
    pass


def _normalize_whitespace(text: str) -> str:
    text = text.replace("\x0c", " ")  # form-feed characters from PDFs
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _extract_pdf(path: Path) -> str:
    import pdfplumber

    chunks = []
    with pdfplumber.open(str(path)) as pdf:
        for page in pdf.pages:
            chunks.append(page.extract_text() or "")
    return "\n".join(chunks)


def _extract_docx(path: Path) -> str:
    import docx

    document = docx.Document(str(path))
    paragraphs = [p.text for p in document.paragraphs]

    # Tables often hold skills / experience in resumes built from templates.
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    paragraphs.append(cell.text)

    return "\n".join(paragraphs)


def _extract_txt(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def _guess_candidate_name(text: str, fallback: str) -> str:
    """
    Best-effort guess of the candidate's name: the first non-empty line
    that looks like a name (short, no digits/@ symbols) is used.
    Falls back to the filename if nothing suitable is found.
    """
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if len(line) > 60 or "@" in line or any(ch.isdigit() for ch in line):
            continue
        words = line.split()
        if 1 <= len(words) <= 4:
            return line
        break
    return fallback


def parse_resume(file_path: str) -> ParsedResume:
    """
    Parse a single resume file into a ParsedResume object.

    Supported formats: .pdf, .docx, .txt
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Resume file not found: {file_path}")

    suffix = path.suffix.lower()
    if suffix == ".pdf":
        raw = _extract_pdf(path)
    elif suffix == ".docx":
        raw = _extract_docx(path)
    elif suffix == ".txt":
        raw = _extract_txt(path)
    else:
        raise UnsupportedFileTypeError(
            f"Unsupported resume format '{suffix}'. Supported: .pdf, .docx, .txt"
        )

    normalized = _normalize_whitespace(raw)
    fallback_name = path.stem.replace("_", " ").replace("-", " ").title()
    name = _guess_candidate_name(normalized, fallback_name)

    return ParsedResume(file_path=str(path), candidate_name=name, raw_text=normalized)


def parse_resumes_in_directory(directory: str) -> list[ParsedResume]:
    """Parse every supported resume file found in a directory."""
    dir_path = Path(directory)
    supported = {".pdf", ".docx", ".txt"}
    files = sorted(p for p in dir_path.iterdir() if p.suffix.lower() in supported)

    parsed = []
    for f in files:
        try:
            parsed.append(parse_resume(str(f)))
        except Exception as exc:  # noqa: BLE001 - surface but don't crash the batch
            print(f"[parser] Skipping '{f.name}': {exc}")
    return parsed
