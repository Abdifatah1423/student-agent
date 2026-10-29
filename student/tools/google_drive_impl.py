from __future__ import annotations

from googleapiclient.discovery import build

from student.tools.google_auth import get_credentials


def move_to_folder(file_id: str, folder_id: str) -> None:
    """Move a Drive file (created by this app, hence drive.file scope is
    enough) into the configured folder. No-op if no folder is configured."""
    if not folder_id:
        return
    creds = get_credentials()
    drive_service = build("drive", "v3", credentials=creds)
    file = drive_service.files().get(fileId=file_id, fields="parents").execute()
    previous_parents = ",".join(file.get("parents", []))
    drive_service.files().update(
        fileId=file_id,
        addParents=folder_id,
        removeParents=previous_parents,
        fields="id, parents",
    ).execute()
