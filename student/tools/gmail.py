from __future__ import annotations

from typing import Any

from claude_agent_sdk import SdkMcpTool, tool

from student.output.markdown_writer import write_email
from student.tools.google_auth import GoogleAuthError


def make_send_email_tool(*, dry_run: bool, my_email: str) -> SdkMcpTool:
    """No recipient parameter, by design: this tool can only ever send to the
    address configured in config.yaml. The agent has no way to supply a
    different 'to' address - it isn't in the schema and my_email is baked in
    via closure, not read from args."""

    @tool(
        "send_briefing_email",
        "Email the finished briefing to the user's own configured address. "
        "There is no recipient parameter - it always goes to the address in "
        "config.yaml. Call this once, at the end, with the finished subject "
        "and HTML body.",
        {"subject": str, "html_body": str},
    )
    async def send_briefing_email(args: dict[str, Any]) -> dict[str, Any]:
        subject = args["subject"]
        html_body = args["html_body"]

        if dry_run:
            path = write_email(subject, html_body)
            return {"content": [{"type": "text", "text": f"Saved to {path} (dry-run, not sent)"}]}

        try:
            from student.tools import gmail_impl

            message_id = gmail_impl.send_to_me(my_email, subject, html_body)
        except GoogleAuthError as exc:
            return {"content": [{"type": "text", "text": f"Error: {exc}"}], "isError": True}

        return {
            "content": [
                {"type": "text", "text": f"Emailed to {my_email} (message id {message_id})"}
            ]
        }

    return send_briefing_email
