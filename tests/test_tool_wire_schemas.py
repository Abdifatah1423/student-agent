"""Regression test for a real bug caught during a live run: the SDK's
shorthand schema form only applies _python_type_to_json_schema() to each
dict value, so a *nested* JSON-schema dict (e.g. for an array-of-objects
field) silently collapses to {"type": "string"} unless the whole
input_schema is written as one top-level JSON Schema object. This checks
the actual wire schema claude_agent_sdk._build_input_schema() produces,
not just the raw value we pass to @tool - that's what caught it."""

from claude_agent_sdk import _build_input_schema

from student.tools.flashcards import make_export_flashcards_tool
from student.tools.sheets import make_create_sheet_tool
from student.tools.state import make_filter_unsent_tool, make_mark_sent_tool


def test_export_flashcards_cards_field_is_a_real_array_of_objects():
    wire = _build_input_schema(make_export_flashcards_tool())
    cards_schema = wire["properties"]["cards"]
    assert cards_schema["type"] == "array"
    assert cards_schema["items"]["type"] == "object"
    assert set(cards_schema["items"]["properties"]) == {"front", "back"}


def test_create_sheet_header_and_rows_fields_are_real_arrays():
    wire = _build_input_schema(make_create_sheet_tool(dry_run=True))
    assert wire["properties"]["header"]["type"] == "array"
    assert wire["properties"]["header"]["items"]["type"] == "string"
    assert wire["properties"]["rows"]["type"] == "array"
    assert wire["properties"]["rows"]["items"]["type"] == "array"


def test_filter_unsent_listings_field_is_a_real_array_of_objects():
    wire = _build_input_schema(make_filter_unsent_tool())
    listings_schema = wire["properties"]["listings"]
    assert listings_schema["type"] == "array"
    assert listings_schema["items"]["type"] == "object"
    assert set(listings_schema["items"]["properties"]) == {"title", "company", "url"}


def test_mark_listings_sent_field_is_a_real_array_of_objects():
    wire = _build_input_schema(make_mark_sent_tool())
    listings_schema = wire["properties"]["listings"]
    assert listings_schema["type"] == "array"
    assert listings_schema["items"]["type"] == "object"
