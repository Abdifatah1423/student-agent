from __future__ import annotations

from pathlib import Path

from docx import Document
from pypdf import PdfReader

MAX_NOTES_CHARS = 200_000  # guard against pathologically large extracted text


def read_local_notes(path: Path) -> str:
    """Extract plain text from a local PDF, DOCX, TXT or MD file."""
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        reader = PdfReader(str(path))
        text = "\n\n".join(page.extract_text() or "" for page in reader.pages)
    elif suffix == ".docx":
        doc = Document(str(path))
        text = "\n".join(p.text for p in doc.paragraphs)
    elif suffix in {".txt", ".md"}:
        text = path.read_text(encoding="utf-8", errors="replace")
    else:
        raise ValueError(f"Unsupported notes file type: {suffix}")

    if len(text) > MAX_NOTES_CHARS:
        text = text[:MAX_NOTES_CHARS] + "\n\n[... truncated, file too long ...]"
    return text
