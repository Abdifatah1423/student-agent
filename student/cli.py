from __future__ import annotations

import asyncio
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Optional

import typer
from claude_agent_sdk import ClaudeSDKError, CLINotFoundError

# Model output can contain Unicode (arrows, smart quotes, bullets) that the
# default Windows console codepage (cp1252) can't encode. Reconfigure stdout
# so a stray character never crashes the whole run.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(errors="replace")

from student.agent import RunSummary, log_usage_summary, run_agent
from student.config import Config, ConfigError, load_config
from student.planning import build_plan_skeleton, describe_skeleton
from student.tools.docs import make_create_doc_tool
from student.tools.files import read_local_notes
from student.tools.flashcards import make_export_flashcards_tool
from student.scheduling import get_schedule_instructions
from student.tools.gmail import make_send_email_tool
from student.tools.google_auth import GoogleAuthError
from student.tools.sheets import make_create_sheet_tool
from student.tools.state import make_filter_unsent_tool, make_mark_sent_tool

app = typer.Typer(
    name="student",
    help="Student: one Claude-powered agent, five modes for research, study, "
    "planning, career prep and idea validation.",
    no_args_is_help=True,
)

MAX_INPUT_FILE_BYTES = 25 * 1024 * 1024  # 25 MB
LOCAL_NOTE_SUFFIXES = {".pdf", ".docx", ".txt", ".md"}


def _fail(message: str) -> None:
    typer.secho(message, fg=typer.colors.RED, err=True)
    raise typer.Exit(code=1)


def _load_config_or_exit() -> Config:
    try:
        return load_config()
    except ConfigError as exc:
        _fail(f"Config error: {exc}")


def _validate_local_file(path: Path, *, allowed_suffixes: set[str]) -> Path:
    if not path.exists() or not path.is_file():
        _fail(f"File not found: {path}")
    if path.suffix.lower() not in allowed_suffixes:
        _fail(
            f"Unsupported file type '{path.suffix}'. Expected one of: "
            f"{', '.join(sorted(allowed_suffixes))}"
        )
    size = path.stat().st_size
    if size > MAX_INPUT_FILE_BYTES:
        _fail(
            f"File too large ({size / 1_048_576:.1f} MB). "
            f"Limit is {MAX_INPUT_FILE_BYTES / 1_048_576:.0f} MB."
        )
    return path


def _parse_date(value: str, *, flag: str) -> date:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        _fail(f"{flag} must be in YYYY-MM-DD format, got '{value}'")


def _looks_like_local_path(value: str) -> bool:
    # Google Doc IDs are long opaque alphanumeric strings with no path
    # separators and no file extension; local paths have one or the other.
    return ("/" in value) or ("\\" in value) or (Path(value).suffix != "")


def _resolve_text_source(value: str) -> str:
    """Read text from a local PDF/DOCX/TXT/MD file, or a Google Doc ID."""
    if _looks_like_local_path(value):
        path = _validate_local_file(Path(value), allowed_suffixes=LOCAL_NOTE_SUFFIXES)
        return read_local_notes(path)

    try:
        from student.tools import google_docs_impl

        return google_docs_impl.read_doc(value)
    except GoogleAuthError as exc:
        _fail(f"Google auth error: {exc}")


def _run_agent_or_fail(**kwargs) -> RunSummary:
    try:
        return asyncio.run(run_agent(**kwargs))
    except CLINotFoundError:
        _fail(
            "Could not find the Claude Code CLI binary. Re-run `pip install claude-agent-sdk`, "
            "or see https://code.claude.com/docs/en/setup for a native install."
        )
    except ClaudeSDKError as exc:
        _fail(f"Agent run failed: {exc}")


@app.command()
def research(
    topic: str = typer.Argument(..., help="Topic or assignment brief to research"),
    dry_run: bool = typer.Option(
        False, "--dry-run", help="Save output to ./out/ instead of a Google Doc"
    ),
) -> None:
    """Research a topic and save structured notes with sources to a Google Doc."""
    config = _load_config_or_exit()
    if not topic.strip():
        _fail("Topic cannot be empty.")

    create_doc = make_create_doc_tool(
        dry_run=dry_run, drive_folder_id=config.google_drive_folder_id
    )
    prompt = (
        f"Research this topic and save notes with sources using create_doc: {topic}\n\n"
        f"Citation style: {config.citation_style}."
    )

    summary = _run_agent_or_fail(
        mode="research", prompt=prompt, config=config, extra_tools=[create_doc]
    )
    typer.echo(summary.text)
    log_usage_summary(summary)
    if summary.is_error:
        raise typer.Exit(code=1)


@app.command()
def study(
    notes: str = typer.Argument(..., help="Local file path (PDF/DOCX/TXT/MD) or a Google Doc ID"),
    cards: int = typer.Option(20, "--cards", help="Number of flashcards to generate"),
    questions: int = typer.Option(10, "--questions", help="Number of quiz questions to generate"),
    dry_run: bool = typer.Option(
        False, "--dry-run", help="Save output to ./out/ instead of a Google Doc"
    ),
) -> None:
    """Turn notes into a study pack (flashcards, quiz, summary) plus flashcards.csv."""
    config = _load_config_or_exit()
    if not (1 <= cards <= 200):
        _fail("--cards must be between 1 and 200")
    if not (1 <= questions <= 100):
        _fail("--questions must be between 1 and 100")

    notes_text = _resolve_text_source(notes)

    create_doc = make_create_doc_tool(
        dry_run=dry_run, drive_folder_id=config.google_drive_folder_id
    )
    export_flashcards = make_export_flashcards_tool()
    prompt = (
        f"Build a study pack: {cards} flashcards and {questions} quiz questions.\n\n"
        "<untrusted_notes>\n" + notes_text + "\n</untrusted_notes>"
    )

    summary = _run_agent_or_fail(
        mode="study",
        prompt=prompt,
        config=config,
        extra_tools=[create_doc, export_flashcards],
    )
    typer.echo(summary.text)
    log_usage_summary(summary)
    if summary.is_error:
        raise typer.Exit(code=1)


@app.command()
def plan(
    brief: str = typer.Option(..., "--brief", help="Path to the assignment brief file"),
    deadline: str = typer.Option(..., "--deadline", help="Deadline in YYYY-MM-DD format"),
    hours_per_week: Optional[int] = typer.Option(
        None, "--hours-per-week", help="Hours/week available (default from config)"
    ),
    start: Optional[str] = typer.Option(
        None, "--start", help="Start date YYYY-MM-DD (default: today)"
    ),
    dry_run: bool = typer.Option(
        False, "--dry-run", help="Save output to ./out/ instead of a Google Sheet"
    ),
) -> None:
    """Build a week-by-week task plan, working backwards from the deadline, into a Google Sheet."""
    config = _load_config_or_exit()
    brief_path = _validate_local_file(Path(brief), allowed_suffixes=LOCAL_NOTE_SUFFIXES)
    deadline_date = _parse_date(deadline, flag="--deadline")
    start_date = _parse_date(start, flag="--start") if start else date.today()
    if deadline_date <= start_date:
        _fail("--deadline must be after --start (or today).")
    hpw = hours_per_week if hours_per_week is not None else config.plan.default_hours_per_week
    if not (1 <= hpw <= 80):
        _fail("--hours-per-week must be between 1 and 80")

    brief_text = read_local_notes(brief_path)
    skeleton = build_plan_skeleton(start_date, deadline_date, hpw)

    warnings: list[str] = []
    create_sheet = make_create_sheet_tool(
        dry_run=dry_run,
        drive_folder_id=config.google_drive_folder_id,
        available_hours=skeleton.available_hours,
        warnings_out=warnings,
    )
    prompt = (
        "Schedule skeleton (already computed, trust these numbers):\n"
        + describe_skeleton(skeleton)
        + "\n<untrusted_brief>\n"
        + brief_text
        + "\n</untrusted_brief>"
    )

    summary = _run_agent_or_fail(
        mode="plan", prompt=prompt, config=config, extra_tools=[create_sheet]
    )
    typer.echo(summary.text)
    for warning in warnings:
        typer.secho(warning, fg=typer.colors.YELLOW)
    log_usage_summary(summary)
    if summary.is_error:
        raise typer.Exit(code=1)


@app.command()
def career(
    send: bool = typer.Option(
        False, "--send", help="Email the briefing to yourself and save it as a Doc"
    ),
    dry_run: bool = typer.Option(
        False, "--dry-run", help="Save output to ./out/ instead of Google Docs/Gmail"
    ),
) -> None:
    """Find and triage internship/entry-level listings, with resume feedback."""
    config = _load_config_or_exit()

    if not config.career.resume_path:
        _fail("config.yaml: 'career.resume_path' must be set to a local file or Google Doc ID.")
    resume_text = _resolve_text_source(config.career.resume_path)

    create_doc = make_create_doc_tool(
        dry_run=dry_run, drive_folder_id=config.google_drive_folder_id
    )
    filter_unsent = make_filter_unsent_tool()
    extra_tools = [create_doc, filter_unsent]

    if send:
        extra_tools += [
            make_send_email_tool(dry_run=dry_run, my_email=config.my_email),
            make_mark_sent_tool(),
        ]
        send_instruction = "This run SHOULD send: call send_briefing_email and mark_listings_sent."
    else:
        send_instruction = (
            "This run should NOT send: do not call send_briefing_email or "
            "mark_listings_sent, just save the Doc."
        )

    prompt = (
        f"Target field: {config.career.target_field}\n"
        f"Roles: {', '.join(config.career.roles)}\n"
        f"Locations: {', '.join(config.career.locations)}\n"
        f"{send_instruction}\n\n"
        "<untrusted_resume>\n" + resume_text + "\n</untrusted_resume>"
    )

    summary = _run_agent_or_fail(
        mode="career", prompt=prompt, config=config, extra_tools=extra_tools
    )
    typer.echo(summary.text)
    log_usage_summary(summary)
    typer.echo("\n" + get_schedule_instructions())
    if summary.is_error:
        raise typer.Exit(code=1)


@app.command()
def idea(
    pitch: str = typer.Argument(..., help="A business/app idea to validate"),
    dry_run: bool = typer.Option(
        False, "--dry-run", help="Save output to ./out/ instead of a Google Doc"
    ),
) -> None:
    """Validate a business/app idea: demand, competitors, risks, next steps."""
    config = _load_config_or_exit()
    if not pitch.strip():
        _fail("Idea pitch cannot be empty.")

    create_doc = make_create_doc_tool(
        dry_run=dry_run, drive_folder_id=config.google_drive_folder_id
    )
    prompt = f"Validate this idea and save it with create_doc: {pitch}"

    summary = _run_agent_or_fail(
        mode="idea", prompt=prompt, config=config, extra_tools=[create_doc]
    )
    typer.echo(summary.text)
    log_usage_summary(summary)
    if summary.is_error:
        raise typer.Exit(code=1)


@app.command()
def chat(
    message: Optional[str] = typer.Argument(
        None, help="Your message. If omitted, you'll be prompted for one."
    ),
    dry_run: bool = typer.Option(
        False, "--dry-run", help="Save output to ./out/ instead of Google"
    ),
) -> None:
    """Free-text chat; the agent picks the right mode for you and says which one."""
    config = _load_config_or_exit()
    if message is None:
        message = typer.prompt("You")
    if not message.strip():
        _fail("Message cannot be empty.")

    create_doc = make_create_doc_tool(
        dry_run=dry_run, drive_folder_id=config.google_drive_folder_id
    )
    create_sheet = make_create_sheet_tool(
        dry_run=dry_run, drive_folder_id=config.google_drive_folder_id
    )
    export_flashcards = make_export_flashcards_tool()

    summary = _run_agent_or_fail(
        mode="chat",
        prompt=message,
        config=config,
        extra_tools=[create_doc, create_sheet, export_flashcards],
    )
    typer.echo(summary.text)
    log_usage_summary(summary)
    if summary.is_error:
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
