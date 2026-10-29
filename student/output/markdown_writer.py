from __future__ import annotations

import csv
import re
from pathlib import Path

OUT_DIR = Path("out")


def _slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug or "untitled"


def write_doc(title: str, markdown: str) -> Path:
    """Write a 'Google Doc' as a markdown file under ./out/. Every mode prompt
    already instructs the agent to write its own Title section, so this
    doesn't prepend one too - that would just duplicate it."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{_slugify(title)}.md"
    path.write_text(markdown, encoding="utf-8")
    return path


def write_sheet(title: str, header: list[str], rows: list[list[str]]) -> Path:
    """Write a 'Google Sheet' as a CSV file under ./out/."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{_slugify(title)}.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)
    return path


def write_flashcards_csv(filename: str, cards: list[tuple[str, str]]) -> Path:
    """Write flashcards as front,back CSV (Anki-importable) under ./out/."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / filename
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["front", "back"])
        writer.writerows(cards)
    return path


def write_email(subject: str, html_body: str) -> Path:
    """Write what would have been emailed as an html file under ./out/."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"email-{_slugify(subject)}.html"
    path.write_text(f"<h1>{subject}</h1>\n{html_body}", encoding="utf-8")
    return path
