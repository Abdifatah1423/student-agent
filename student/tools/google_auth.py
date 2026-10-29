from __future__ import annotations

from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

# Least-privilege scopes only - see README "Security design" for why each one
# is here. In particular: gmail.send (never gmail.readonly - this app must
# never be able to read the user's inbox) and drive.file (scoped to files
# this app creates/opens, not full Drive access).
SCOPES = [
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/documents",
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive.file",
]

CREDENTIALS_PATH = Path("credentials.json")
TOKEN_PATH = Path("token.json")


class GoogleAuthError(RuntimeError):
    pass


def get_credentials() -> Credentials:
    """Load a cached token, refresh it if expired, or run the one-time OAuth
    consent flow if neither exists yet. Never logs the token or API key."""
    creds: Credentials | None = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
        return creds

    if not CREDENTIALS_PATH.exists():
        raise GoogleAuthError(
            f"{CREDENTIALS_PATH} not found. Follow the Google Cloud Console setup "
            "steps in the README, then download your OAuth client credentials "
            f"to {CREDENTIALS_PATH}."
        )

    flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_PATH), SCOPES)
    creds = flow.run_local_server(port=0)
    TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
    return creds
