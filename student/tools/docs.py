from __future__ import annotations

from typing import Any

from claude_agent_sdk import SdkMcpTool, tool

from student.output.markdown_writer import write_doc
from student.tools.google_auth import GoogleAuthError


def make_create_doc_tool(*, dry_run: bool, drive_folder_id: str = "") -> SdkMcpTool:
    """Build the create_doc tool. In dry-run mode it writes markdown to ./out/;
    otherwise it creates a real Google Doc."""

    @tool(
        "create_doc",
        "Save the final written result (research notes, study pack, idea brief, "
        "career briefing) as a Google Doc, or as a markdown file in ./out/ during "
        "--dry-run. Call this exactly once, at the end, with the complete markdown.",
        {"title": str, "markdown": str},
    )
    async def create_doc(args: dict[str, Any]) -> dict[str, Any]:
        title = args["title"]
        markdown = args["markdown"]

        if dry_run:
            path = write_doc(title, markdown)
            return {"content": [{"type": "text", "text": f"Saved to {path}"}]}

        try:
            from student.tools import google_docs_impl

            url = google_docs_impl.create_doc(title, markdown, folder_id=drive_folder_id)
        except GoogleAuthError as exc:
            return {"content": [{"type": "text", "text": f"Error: {exc}"}], "isError": True}

        return {"content": [{"type": "text", "text": f"Saved to Google Doc: {url}"}]}

    return create_doc
