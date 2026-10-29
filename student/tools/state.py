from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any

from claude_agent_sdk import SdkMcpTool, tool

DB_PATH = Path("student_state.db")

LISTING_ITEMS_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "title": {"type": "string"},
            "company": {"type": "string"},
            "url": {"type": "string"},
        },
        "required": ["title", "company", "url"],
    },
}

LISTINGS_INPUT_SCHEMA = {
    "type": "object",
    "properties": {"listings": LISTING_ITEMS_SCHEMA},
    "required": ["listings"],
}


def _listing_key(title: str, company: str, url: str) -> str:
    raw = f"{company.strip().lower()}|{title.strip().lower()}|{url.strip().lower()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _connect(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS sent_listings (
            listing_key TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            company TEXT NOT NULL,
            url TEXT NOT NULL,
            sent_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
        """
    )
    return conn


def filter_unsent(listings: list[dict], db_path: Path = DB_PATH) -> list[dict]:
    conn = _connect(db_path)
    try:
        unsent = []
        for listing in listings:
            key = _listing_key(listing["title"], listing["company"], listing["url"])
            row = conn.execute(
                "SELECT 1 FROM sent_listings WHERE listing_key = ?", (key,)
            ).fetchone()
            if row is None:
                unsent.append(listing)
        return unsent
    finally:
        conn.close()


def mark_sent(listings: list[dict], db_path: Path = DB_PATH) -> None:
    conn = _connect(db_path)
    try:
        for listing in listings:
            key = _listing_key(listing["title"], listing["company"], listing["url"])
            conn.execute(
                "INSERT OR IGNORE INTO sent_listings (listing_key, title, company, url) "
                "VALUES (?, ?, ?, ?)",
                (key, listing["title"], listing["company"], listing["url"]),
            )
        conn.commit()
    finally:
        conn.close()


def make_filter_unsent_tool(*, db_path: Path = DB_PATH) -> SdkMcpTool:
    @tool(
        "filter_unsent_listings",
        "Given candidate job/internship listings, return only the ones not "
        "already sent to the user in a previous run. Call this after gathering "
        "candidates, before picking your final top 3.",
        LISTINGS_INPUT_SCHEMA,
    )
    async def filter_unsent_listings(args: dict[str, Any]) -> dict[str, Any]:
        unsent = filter_unsent(args["listings"], db_path)
        return {"content": [{"type": "text", "text": json.dumps(unsent)}]}

    return filter_unsent_listings


def make_mark_sent_tool(*, db_path: Path = DB_PATH) -> SdkMcpTool:
    @tool(
        "mark_listings_sent",
        "Record that these listings have now been sent to the user, so future "
        "runs skip them. Call this once, at the end, with exactly the listings "
        "you included in this briefing.",
        LISTINGS_INPUT_SCHEMA,
    )
    async def mark_listings_sent(args: dict[str, Any]) -> dict[str, Any]:
        mark_sent(args["listings"], db_path)
        return {
            "content": [
                {"type": "text", "text": f"Marked {len(args['listings'])} listings as sent."}
            ]
        }

    return mark_listings_sent
