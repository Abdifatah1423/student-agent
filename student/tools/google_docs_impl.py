from __future__ import annotations

from googleapiclient.discovery import build

from student.tools import google_drive_impl
from student.tools.google_auth import get_credentials


def create_doc(title: str, markdown: str, *, folder_id: str = "") -> str:
    """Create a Google Doc with the given title and plain-text body, then
    move it into the configured Drive folder if one is set.

    v1 inserts the markdown as plain text (headings keep their literal '#'
    characters) - converting markdown to real Docs formatting is a nice-to-have
    for later, not required for the content to be readable and useful."""
    creds = get_credentials()
    docs_service = build("docs", "v1", credentials=creds)

    doc = docs_service.documents().create(body={"title": title}).execute()
    doc_id = doc["documentId"]

    docs_service.documents().batchUpdate(
        documentId=doc_id,
        body={"requests": [{"insertText": {"location": {"index": 1}, "text": markdown}}]},
    ).execute()

    google_drive_impl.move_to_folder(doc_id, folder_id)
    return f"https://docs.google.com/document/d/{doc_id}/edit"


def read_doc(doc_id: str) -> str:
    """Read the plain text content of an existing Google Doc by its ID."""
    creds = get_credentials()
    docs_service = build("docs", "v1", credentials=creds)
    doc = docs_service.documents().get(documentId=doc_id).execute()

    parts: list[str] = []
    for element in doc.get("body", {}).get("content", []):
        paragraph = element.get("paragraph")
        if not paragraph:
            continue
        for run in paragraph.get("elements", []):
            text_run = run.get("textRun")
            if text_run:
                parts.append(text_run.get("content", ""))
    return "".join(parts)
