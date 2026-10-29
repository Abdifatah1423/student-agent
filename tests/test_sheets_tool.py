import asyncio

from student.tools.sheets import make_create_sheet_tool


def test_create_sheet_dry_run_writes_csv(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    create_sheet = make_create_sheet_tool(dry_run=True)

    result = asyncio.run(
        create_sheet.handler(
            {"title": "My Plan", "header": ["Week", "Task"], "rows": [["1", "Read brief"]]}
        )
    )

    saved_path = tmp_path / "out" / "my-plan.csv"
    assert saved_path.exists()
    assert "Saved to" in result["content"][0]["text"]


def test_create_sheet_warns_when_estimated_hours_exceed_budget(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    warnings: list[str] = []
    create_sheet = make_create_sheet_tool(
        dry_run=True, available_hours=10, warnings_out=warnings
    )

    result = asyncio.run(
        create_sheet.handler(
            {
                "title": "Overbooked Plan",
                "header": ["Week", "Task", "Est. hours"],
                "rows": [["1", "Draft", "6"], ["2", "Review", "7"]],
            }
        )
    )

    assert len(warnings) == 1
    assert "exceed" in warnings[0]
    assert "exceed" in result["content"][0]["text"]


def test_create_sheet_no_warning_when_within_budget(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    warnings: list[str] = []
    create_sheet = make_create_sheet_tool(
        dry_run=True, available_hours=20, warnings_out=warnings
    )

    asyncio.run(
        create_sheet.handler(
            {
                "title": "Fine Plan",
                "header": ["Week", "Task", "Est. hours"],
                "rows": [["1", "Draft", "6"], ["2", "Review", "7"]],
            }
        )
    )

    assert warnings == []
