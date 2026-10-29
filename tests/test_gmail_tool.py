import asyncio

from student.tools.gmail import make_send_email_tool


def _collect_keys(obj) -> set[str]:
    keys: set[str] = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            keys.add(k)
            keys |= _collect_keys(v)
    elif isinstance(obj, (list, tuple)):
        for item in obj:
            keys |= _collect_keys(item)
    return keys


def test_send_email_tool_schema_has_no_recipient_field():
    """Security property: the agent must have no way to supply a recipient -
    no 'to'/'recipient'/'email'/'address' key anywhere in the tool's schema."""
    tool = make_send_email_tool(dry_run=True, my_email="me@example.com")
    keys = _collect_keys(tool.input_schema)

    assert {"subject", "html_body"} <= keys
    for forbidden in ("to", "recipient", "email", "address"):
        assert forbidden not in keys


def test_send_email_tool_dry_run_writes_locally_without_credentials(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    tool = make_send_email_tool(dry_run=True, my_email="me@example.com")

    result = asyncio.run(tool.handler({"subject": "Hi", "html_body": "<p>hi</p>"}))

    assert (tmp_path / "out").exists()
    assert "dry-run" in result["content"][0]["text"]
