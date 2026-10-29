import base64
from unittest.mock import MagicMock, patch

from student.tools import gmail_impl


def test_send_to_me_sends_html_to_configured_address_only():
    fake_service = MagicMock()
    fake_service.users().messages().send().execute.return_value = {"id": "msg123"}

    with patch("student.tools.gmail_impl.get_credentials", return_value=MagicMock()), \
         patch("student.tools.gmail_impl.build", return_value=fake_service):
        message_id = gmail_impl.send_to_me("me@example.com", "Subject", "<p>body</p>")

    assert message_id == "msg123"
    send_call = fake_service.users().messages().send.call_args
    assert send_call.kwargs["userId"] == "me"
    raw = send_call.kwargs["body"]["raw"]
    decoded = base64.urlsafe_b64decode(raw).decode("utf-8")
    assert "me@example.com" in decoded
    assert "Subject" in decoded
    assert "<p>body</p>" in decoded
