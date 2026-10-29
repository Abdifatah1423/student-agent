import pytest
from docx import Document

from student.tools.files import read_local_notes


def test_read_txt_notes(tmp_path):
    path = tmp_path / "notes.txt"
    path.write_text("Firewalls filter traffic by rule.", encoding="utf-8")
    assert "Firewalls filter traffic" in read_local_notes(path)


def test_read_md_notes(tmp_path):
    path = tmp_path / "notes.md"
    path.write_text("# ACLs\n\nAn ACL is a list of rules.", encoding="utf-8")
    assert "ACL is a list of rules" in read_local_notes(path)


def test_read_docx_notes(tmp_path):
    path = tmp_path / "notes.docx"
    doc = Document()
    doc.add_paragraph("Stateful firewalls track connection state.")
    doc.save(str(path))
    assert "Stateful firewalls track connection state" in read_local_notes(path)


def test_unsupported_suffix_raises(tmp_path):
    path = tmp_path / "notes.exe"
    path.write_bytes(b"not actually notes")
    with pytest.raises(ValueError):
        read_local_notes(path)


def test_oversized_text_is_truncated(tmp_path, monkeypatch):
    import student.tools.files as files_mod

    monkeypatch.setattr(files_mod, "MAX_NOTES_CHARS", 50)
    path = tmp_path / "notes.txt"
    path.write_text("x" * 1000, encoding="utf-8")
    result = read_local_notes(path)
    assert "truncated" in result
    assert len(result) < 200
