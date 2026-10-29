from unittest.mock import MagicMock, patch

from student.tools import google_docs_impl


def test_create_doc_calls_docs_api_and_returns_url():
    fake_service = MagicMock()
    fake_service.documents().create().execute.return_value = {"documentId": "doc123"}

    with patch("student.tools.google_docs_impl.get_credentials", return_value=MagicMock()), \
         patch("student.tools.google_docs_impl.build", return_value=fake_service), \
         patch("student.tools.google_drive_impl.move_to_folder") as move_mock:
        url = google_docs_impl.create_doc("Title", "## body", folder_id="folder1")

    assert url == "https://docs.google.com/document/d/doc123/edit"
    move_mock.assert_called_once_with("doc123", "folder1")
    fake_service.documents().batchUpdate.assert_called()


def test_read_doc_extracts_plain_text():
    fake_doc = {
        "body": {
            "content": [
                {"paragraph": {"elements": [{"textRun": {"content": "Hello "}}]}},
                {"paragraph": {"elements": [{"textRun": {"content": "World\n"}}]}},
            ]
        }
    }
    fake_service = MagicMock()
    fake_service.documents().get().execute.return_value = fake_doc

    with patch("student.tools.google_docs_impl.get_credentials", return_value=MagicMock()), \
         patch("student.tools.google_docs_impl.build", return_value=fake_service):
        text = google_docs_impl.read_doc("doc123")

    assert text == "Hello World\n"
