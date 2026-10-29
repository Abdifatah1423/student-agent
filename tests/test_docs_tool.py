import asyncio

from student.tools.docs import make_create_doc_tool


def test_create_doc_dry_run_writes_markdown_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    create_doc = make_create_doc_tool(dry_run=True)

    result = asyncio.run(create_doc.handler({"title": "My Topic", "markdown": "## hello"}))

    saved_path = tmp_path / "out" / "my-topic.md"
    assert saved_path.exists()
    assert "## hello" in saved_path.read_text(encoding="utf-8")
    assert "Saved to" in result["content"][0]["text"]
