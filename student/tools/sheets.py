from __future__ import annotations

from typing import Any

from claude_agent_sdk import SdkMcpTool, tool

from student.output.markdown_writer import write_sheet
from student.tools.google_auth import GoogleAuthError


def make_create_sheet_tool(
    *,
    dry_run: bool,
    drive_folder_id: str = "",
    available_hours: int | None = None,
    warnings_out: list[str] | None = None,
) -> SdkMcpTool:
    """Build the create_sheet tool. If available_hours is given, the handler
    sums an 'Est. hours' column (if present) and appends warnings_out - a
    deterministic check, not a self-report from the agent - whenever the
    total exceeds the budget."""

    if warnings_out is None:
        warnings_out = []

    @tool(
        "create_sheet",
        "Save the final result as a Google Sheet, or as a CSV file in ./out/ "
        "during --dry-run. Call this exactly once, at the end, with a header "
        "row and the data rows (every row the same length as the header).",
        {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "header": {"type": "array", "items": {"type": "string"}},
                "rows": {
                    "type": "array",
                    "items": {"type": "array", "items": {"type": "string"}},
                },
            },
            "required": ["title", "header", "rows"],
        },
    )
    async def create_sheet(args: dict[str, Any]) -> dict[str, Any]:
        title = args["title"]
        header = args["header"]
        rows = args["rows"]

        if available_hours is not None and "Est. hours" in header:
            idx = header.index("Est. hours")
            total_hours = 0.0
            for row in rows:
                try:
                    total_hours += float(row[idx])
                except (ValueError, IndexError, TypeError):
                    pass
            if total_hours > available_hours:
                warnings_out.append(
                    f"Warning: estimated total hours ({total_hours:g}) exceed the "
                    f"hours available before the deadline ({available_hours})."
                )

        if dry_run:
            path = write_sheet(title, header, rows)
            result_text = f"Saved to {path}"
        else:
            try:
                from student.tools import google_sheets_impl

                url = google_sheets_impl.create_sheet(
                    title, header, rows, folder_id=drive_folder_id
                )
            except GoogleAuthError as exc:
                return {"content": [{"type": "text", "text": f"Error: {exc}"}], "isError": True}
            result_text = f"Saved to Google Sheet: {url}"

        if warnings_out:
            result_text += "\n" + "\n".join(warnings_out)

        return {"content": [{"type": "text", "text": result_text}]}

    return create_sheet
