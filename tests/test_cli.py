from typer.testing import CliRunner

from student.cli import app

runner = CliRunner()


def _write_config(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text("ANTHROPIC_API_KEY=sk-ant-test\n", encoding="utf-8")
    (tmp_path / "config.yaml").write_text(
        "my_email: me@example.com\n"
        "plan:\n  default_hours_per_week: 8\n"
        "career:\n  resume_path: resume.txt\n",
        encoding="utf-8",
    )


def test_help_lists_all_six_commands():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    for name in ["research", "study", "plan", "career", "idea", "chat"]:
        assert name in result.output


def test_research_fails_without_config(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    result = runner.invoke(app, ["research", "topic", "--dry-run"])
    assert result.exit_code == 1
    assert "Config error" in result.output


def test_research_rejects_empty_topic(tmp_path, monkeypatch):
    _write_config(tmp_path, monkeypatch)
    result = runner.invoke(app, ["research", "   ", "--dry-run"])
    assert result.exit_code == 1
    assert "cannot be empty" in result.output


def test_study_rejects_bad_card_count(tmp_path, monkeypatch):
    _write_config(tmp_path, monkeypatch)
    (tmp_path / "notes.txt").write_text("notes", encoding="utf-8")
    result = runner.invoke(app, ["study", "notes.txt", "--cards", "999"])
    assert result.exit_code == 1
    assert "--cards" in result.output


def test_study_rejects_missing_file(tmp_path, monkeypatch):
    _write_config(tmp_path, monkeypatch)
    result = runner.invoke(app, ["study", "missing.txt"])
    assert result.exit_code == 1
    assert "File not found" in result.output


def test_plan_rejects_deadline_before_start(tmp_path, monkeypatch):
    _write_config(tmp_path, monkeypatch)
    (tmp_path / "brief.txt").write_text("brief", encoding="utf-8")
    result = runner.invoke(app, ["plan", "--brief", "brief.txt", "--deadline", "2020-01-01"])
    assert result.exit_code == 1
    assert "must be after" in result.output


def test_plan_rejects_bad_hours_per_week(tmp_path, monkeypatch):
    _write_config(tmp_path, monkeypatch)
    (tmp_path / "brief.txt").write_text("brief", encoding="utf-8")
    result = runner.invoke(
        app,
        ["plan", "--brief", "brief.txt", "--deadline", "2099-01-01", "--hours-per-week", "999"],
    )
    assert result.exit_code == 1
    assert "--hours-per-week" in result.output


def test_plan_rejects_bad_deadline_format(tmp_path, monkeypatch):
    _write_config(tmp_path, monkeypatch)
    (tmp_path / "brief.txt").write_text("brief", encoding="utf-8")
    result = runner.invoke(app, ["plan", "--brief", "brief.txt", "--deadline", "not-a-date"])
    assert result.exit_code == 1
    assert "YYYY-MM-DD" in result.output


def test_idea_rejects_empty_pitch(tmp_path, monkeypatch):
    _write_config(tmp_path, monkeypatch)
    result = runner.invoke(app, ["idea", "  "])
    assert result.exit_code == 1
    assert "cannot be empty" in result.output


def test_career_fails_without_resume_path(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text("ANTHROPIC_API_KEY=sk-ant-test\n", encoding="utf-8")
    (tmp_path / "config.yaml").write_text("my_email: me@example.com\n", encoding="utf-8")
    result = runner.invoke(app, ["career", "--dry-run"])
    assert result.exit_code == 1
    assert "resume_path" in result.output
