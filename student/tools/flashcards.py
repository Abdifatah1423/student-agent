from __future__ import annotations

from typing import Any

from claude_agent_sdk import SdkMcpTool, tool

from student.output.markdown_writer import write_flashcards_csv


def make_export_flashcards_tool() -> SdkMcpTool:
    """Flashcards always land as a local Anki-importable CSV, dry-run or not -
    there's no Google destination for this one."""

    @tool(
        "export_flashcards",
        "Export flashcards as a front,back CSV file (Anki-importable) to "
        "./out/flashcards.csv. Call this once with the same flashcards you put "
        "in the study pack Doc.",
        {
            "type": "object",
            "properties": {
                "cards": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "front": {"type": "string"},
                            "back": {"type": "string"},
                        },
                        "required": ["front", "back"],
                    },
                }
            },
            "required": ["cards"],
        },
    )
    async def export_flashcards(args: dict[str, Any]) -> dict[str, Any]:
        cards = args["cards"]
        pairs = [(c["front"], c["back"]) for c in cards]
        path = write_flashcards_csv("flashcards.csv", pairs)
        return {"content": [{"type": "text", "text": f"Saved {len(pairs)} flashcards to {path}"}]}

    return export_flashcards
