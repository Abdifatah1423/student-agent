from unittest.mock import MagicMock, patch

from student.tools import google_sheets_impl


def test_create_sheet_freezes_bolds_header_and_adds_status_dropdown():
    fake_service = MagicMock()
    fake_service.spreadsheets().create().execute.return_value = {
        "spreadsheetId": "sheet123",
        "sheets": [{"properties": {"sheetId": 0}}],
    }

    with patch("student.tools.google_sheets_impl.get_credentials", return_value=MagicMock()), \
         patch("student.tools.google_sheets_impl.build", return_value=fake_service), \
         patch("student.tools.google_drive_impl.move_to_folder") as move_mock:
        url = google_sheets_impl.create_sheet(
            "My Plan",
            ["Week", "Task", "Status"],
            [["1", "Draft", "Not started"]],
            folder_id="folder1",
        )

    assert url == "https://docs.google.com/spreadsheets/d/sheet123/edit"
    move_mock.assert_called_once_with("sheet123", "folder1")

    batch_call = fake_service.spreadsheets().batchUpdate.call_args
    requests = batch_call.kwargs["body"]["requests"]
    kinds = [list(r.keys())[0] for r in requests]
    assert "updateSheetProperties" in kinds
    assert "repeatCell" in kinds
    assert "setDataValidation" in kinds


def test_create_sheet_skips_status_dropdown_when_no_status_column():
    fake_service = MagicMock()
    fake_service.spreadsheets().create().execute.return_value = {
        "spreadsheetId": "sheet123",
        "sheets": [{"properties": {"sheetId": 0}}],
    }

    with patch("student.tools.google_sheets_impl.get_credentials", return_value=MagicMock()), \
         patch("student.tools.google_sheets_impl.build", return_value=fake_service), \
         patch("student.tools.google_drive_impl.move_to_folder"):
        google_sheets_impl.create_sheet("My Plan", ["Week", "Task"], [["1", "Draft"]])

    batch_call = fake_service.spreadsheets().batchUpdate.call_args
    requests = batch_call.kwargs["body"]["requests"]
    kinds = [list(r.keys())[0] for r in requests]
    assert "setDataValidation" not in kinds
