from __future__ import annotations

import base64
from email.mime.text import MIMEText

from googleapiclient.discovery import build

from student.tools.google_auth import get_credentials


def send_to_me(my_email: str, subject: str, html_body: str) -> str:
    """Send an HTML email. my_email always comes from config.yaml, never from
    agent-controlled input - see tools/gmail.py for why there's no recipient
    parameter at all."""
    creds = get_credentials()
    gmail_service = build("gmail", "v1", credentials=creds)

    message = MIMEText(html_body, "html")
    message["to"] = my_email
    message["subject"] = subject
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")

    sent = gmail_service.users().messages().send(userId="me", body={"raw": raw}).execute()
    return sent.get("id", "")
