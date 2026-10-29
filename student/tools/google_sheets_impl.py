from __future__ import annotations

from googleapiclient.discovery import build

from student.tools import google_drive_impl
from student.tools.google_auth import get_credentials

STATUS_OPTIONS = ["Not started", "In progress", "Done"]


def create_sheet(title: str, header: list[str], rows: list[list[str]], *, folder_id: str = "") -> str:
    """Create a Google Sheet, freeze + bold the header row, add a dropdown
    for a 'Status' column if present, then move it into the configured
    Drive folder if one is set."""
    creds = get_credentials()
    sheets_service = build("sheets", "v4", credentials=creds)

    spreadsheet = sheets_service.spreadsheets().create(body={"properties": {"title": title}}).execute()
    spreadsheet_id = spreadsheet["spreadsheetId"]
    sheet_id = spreadsheet["sheets"][0]["properties"]["sheetId"]

    sheets_service.spreadsheets().values().update(
        spreadsheetId=spreadsheet_id,
        range="A1",
        valueInputOption="RAW",
        body={"values": [header] + rows},
    ).execute()

    requests = [
        {
            "updateSheetProperties": {
                "properties": {"sheetId": sheet_id, "gridProperties": {"frozenRowCount": 1}},
                "fields": "gridProperties.frozenRowCount",
            }
        },
        {
            "repeatCell": {
                "range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": 1},
                "cell": {"userEnteredFormat": {"textFormat": {"bold": True}}},
                "fields": "userEnteredFormat.textFormat.bold",
            }
        },
    ]

    if "Status" in header:
        status_col = header.index("Status")
        requests.append(
            {
                "setDataValidation": {
                    "range": {
                        "sheetId": sheet_id,
                        "startRowIndex": 1,
                        "startColumnIndex": status_col,
                        "endColumnIndex": status_col + 1,
                    },
                    "rule": {
                        "condition": {
                            "type": "ONE_OF_LIST",
                            "values": [{"userEnteredValue": v} for v in STATUS_OPTIONS],
                        },
                        "showCustomUi": True,
                        "strict": True,
                    },
                }
            }
        )

    sheets_service.spreadsheets().batchUpdate(
        spreadsheetId=spreadsheet_id, body={"requests": requests}
    ).execute()

    google_drive_impl.move_to_folder(spreadsheet_id, folder_id)
    return f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit"
