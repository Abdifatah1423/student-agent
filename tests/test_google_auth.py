import pytest

from student.tools.google_auth import GoogleAuthError, get_credentials


def test_get_credentials_fails_clearly_without_credentials_json(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(GoogleAuthError, match="credentials.json"):
        get_credentials()
