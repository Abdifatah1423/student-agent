from __future__ import annotations

from googleapiclient.discovery import build

from student.output.docs_markdown import markdown_to_docs_requests
from student.tools import google_drive_impl
from student.tools.google_auth import get_credentials


def create_doc(title: str, markdown: str, *, folder_id: str = "") -> str:
    """Create a Google Doc from the agent's markdown, converted to real Docs
    formatting (headings, bold, links, inline code, bullet/numbered lists),
    then move it into the configured Drive folder if one is set."""
    creds = get_credentials()
    docs_service = build("docs", "v1", credentials=creds)

    doc = docs_service.documents().create(body={"title": title}).execute()
    doc_id = doc["documentId"]

    requests = markdown_to_docs_requests(markdown)
    if requests:
        docs_service.documents().batchUpdate(
            documentId=doc_id, body={"requests": requests}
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
