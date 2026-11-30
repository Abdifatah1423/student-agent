# Student

A Claude-powered CLI agent for the repetitive groundwork of student life: research, study material, assignment planning, career prep, and idea validation. One agent, five modes, saved straight to Google Docs/Sheets/Gmail — or to local files with `--dry-run`, no Google account required.

```
student research "Ransomware attacks on healthcare in Southeast Asia, 2020-2026" --dry-run
student study notes/week5-firewalls-and-acls.pdf --cards 25
student plan --brief briefs/network-security-report.txt --deadline 2026-12-05 --hours-per-week 10
student career --send
student idea "A phishing-awareness training app for small businesses"
student chat
```

## Architecture

One Claude agent, five mode-specific prompts layered on a shared system prompt, and a small set of narrow custom tools instead of general-purpose file/shell access.

```mermaid
flowchart TD
    CLI["cli.py (Typer)<br/>parses args, validates input,<br/>loads config.yaml + .env"]
    AGENT["agent.py<br/>builds ClaudeAgentOptions:<br/>system.md + mode.md,<br/>disallowed_tools lockdown,<br/>max_turns, model"]
    SDK["claude_agent_sdk.query()<br/>WebSearch / WebFetch built in"]
    TOOLS["Custom MCP tools<br/>create_doc · create_sheet · export_flashcards<br/>filter_unsent_listings · mark_listings_sent · send_briefing_email"]
    DRY{"--dry-run?"}
    OUT["output/markdown_writer.py<br/>./out/*.md .csv .html"]
    GOOGLE["tools/google_*_impl.py<br/>Docs · Sheets · Gmail · Drive<br/>(OAuth via google_auth.py)"]
    STATE["tools/state.py<br/>SQLite sent-listing dedup"]

    CLI --> AGENT --> SDK
    SDK -->|"tool calls"| TOOLS
    TOOLS --> DRY
    DRY -->|yes| OUT
    DRY -->|no| GOOGLE
    TOOLS -.->|career mode| STATE
```

The agent never gets `Bash`, `Read`, `Write`, or `Edit` — only `WebSearch`, `WebFetch`, and the handful of narrow tools above (see [Security design](#security-design)).

## Setup

### 1. Python environment

Requires Python 3.11+.

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
```

### 2. Anthropic API key

Copy `.env.example` to `.env` and fill in your key from [platform.claude.com](https://platform.claude.com/):

```
ANTHROPIC_API_KEY=sk-ant-...
```

### 3. App config

Copy `config.example.yaml` to `config.yaml` and fill in `my_email` at minimum. This is the **only** address the Gmail tool can ever send to (see [Security design](#security-design)).

### 4. Try it without Google

Every mode supports `--dry-run`, which writes output to `./out/` instead of Google — no OAuth setup needed:

```powershell
student research "topic" --dry-run
```

### 5. Google Cloud Console setup (for real Docs/Sheets/Gmail output)

1. **Create a project.** Go to the [Google Cloud Console](https://console.cloud.google.com/), click the project dropdown (top left) → **New Project**. Name it anything (e.g. "student-agent"), then **Create**.
2. **Enable the APIs.** With your new project selected, go to **APIs & Services → Library** and enable, one at a time: **Google Docs API**, **Google Sheets API**, **Gmail API**, **Google Drive API**.
3. **Configure the OAuth consent screen.** Go to **APIs & Services → OAuth consent screen**.
   - User type: **External** (unless you have a Google Workspace org; then **Internal** is fine too).
   - Fill in an app name (e.g. "Student Agent") and your own email as support/developer contact.
   - On the **Scopes** step, you don't need to add anything manually — the app requests scopes at runtime.
   - On the **Test users** step, add your own Google account email. Leave the app in **Testing** mode — it never needs to go through Google's verification review since only you use it.
4. **Create OAuth client credentials.** Go to **APIs & Services → Credentials → Create Credentials → OAuth client ID**.
   - Application type: **Desktop app**.
   - Name it anything, click **Create**.
   - Click **Download JSON** on the credential you just created.
5. **Install the credentials.** Save the downloaded file as `credentials.json` in the project root (same folder as `config.yaml`). This file is gitignored — never commit it.
6. **First run.** The first time any mode needs Google (i.e. not `--dry-run`), a browser window opens asking you to sign in and approve the scopes below. After approving once, a `token.json` is cached locally (also gitignored) and refreshed automatically — no browser popup on later runs.

## Usage

Every command accepts `--dry-run` to write to `./out/` instead of Google.

| Command | Key options | Output |
|---|---|---|
| `student research "<topic>"` | — | Doc: notes + sources, grouped by theme |
| `student study <file-or-doc-id>` | `--cards N` (default 20), `--questions N` (default 10) | Doc: flashcards + quiz + answer key + summary; `out/flashcards.csv` |
| `student plan --brief <file> --deadline YYYY-MM-DD` | `--hours-per-week N`, `--start YYYY-MM-DD` | Sheet: week-by-week plan, frozen/bold header, Status dropdown |
| `student career` | `--send` (email + mark as sent) | Doc: briefing; email (if `--send`); prints scheduling instructions |
| `student idea "<pitch>"` | — | Doc: problem, demand, competitors, risks, next steps |
| `student chat ["<message>"]` | — | Agent picks a mode, announces which, and saves accordingly |

`study` and `career`'s resume accept either a local `.pdf/.docx/.txt/.md` file or a Google Doc ID (reading a Doc requires Google setup — see below).

## Testing

```powershell
pytest
```

53 tests, all offline: Google APIs are mocked (`unittest.mock`), and nothing calls the real Claude API or a real Google account. Coverage includes the security-critical properties — the `disallowed_tools` lockdown (`tests/test_agent.py`), the Gmail tool's schema having no recipient field at all (`tests/test_gmail_tool.py`), and the *actual wire schema* the SDK sends for every tool with a nested array/object field (`tests/test_tool_wire_schemas.py`, added after a live run caught a real bug there — see Status) — plus CLI input validation, plan-mode date math, SQLite dedup, the dry-run writers, and the markdown-to-Google-Docs formatter (including UTF-16 index math, since Docs counts an emoji as two characters).

## Known limitations

- **Google Cloud now requires 2-step verification** on the account that owns the Cloud project (enforced since November 2026), so turn it on before step 5 of setup or the console blocks you.
- **The app stays in Testing mode**, so the consent screen shows "Google hasn't verified this app" and only accounts listed under **Audience → Test users** can sign in. Anyone else gets `Error 403: access_denied`.
- **Markdown tables arrive in Google Docs as plain text.** `student/output/docs_markdown.py` converts headings, bold, links (including bare URLs), inline code, code blocks, and bullet/numbered lists (including nesting) into real Docs formatting, but tables and italics are left as-is. Dry-run `.md` files render fully in any markdown viewer.
- **Chat mode has a narrower toolset than the dedicated commands.** It can write Docs/Sheets/flashcards but not send email or de-duplicate career listings — for career requests it tells the user to run `student career` directly, which has the resume-matching and SQLite dedup chat mode doesn't.
- **`max_turns` is a hard stop, so a run that hits it saves nothing.** A live career run configured for 25 turns spent them all on web searches and was cut off before writing the Doc or sending the email (an earlier dry run had reported `num_turns=50` against the same limit, so how the SDK counts turns isn't fully predictable). Career mode's default is now 40, and its prompt caps research at about 12 searches/fetches so the save/send steps always get turns. If a mode fails with `Reached maximum number of turns`, raise its `max_turns` in `config.yaml`.

## Career mode: dedup and scheduling

Career mode tracks which listings it has already sent you in `student_state.db` (SQLite, gitignored), keyed by a hash of title+company+url. Every run calls `filter_unsent_listings` to drop anything already sent before picking its top 3; `mark_listings_sent` only runs when you pass `--send`, so dry-run and preview runs never consume the dedup list.

To get the weekly briefing automatically, run `student career --send` after setup and it will print OS-specific scheduling instructions (Windows Task Scheduler or cron) for every Monday at 8:00am MYT — `student/scheduling.py` detects your OS and fills in the exact path to the installed `student` command for you.

## Security design

This is a cybersecurity-student portfolio project, so the security choices are deliberate, not incidental:

- **Least-privilege OAuth scopes only**, in `student/tools/google_auth.py`:
  - `gmail.send` — can send mail, **cannot read the inbox**. There is no `gmail.readonly` anywhere in this codebase.
  - `documents` — create/read Google Docs (research notes, study packs, idea briefs, career briefings; and reading notes from a Doc ID in Study mode).
  - `spreadsheets` — create the Plan mode Google Sheet, including header formatting.
  - `drive.file` — scoped to files **this app** creates or opens, not full Drive access (`drive.file`, never the broad `drive` scope).
- **The Gmail tool has no recipient parameter.** `student/tools/gmail.py`'s `send_briefing_email` tool schema only accepts `subject` and `html_body`. The destination address is baked in from `config.yaml` via closure — it is never read from agent-controlled arguments, so the agent has no way to email anyone but you. Verified mechanically in `tests/test_gmail_tool.py`.
- **Tool allowlist via hard lockout, not auto-approval.** `allowed_tools` in the Agent SDK only auto-approves tools — it does **not** restrict what's available. The actual enforcement, in `student/agent.py`, is `disallowed_tools`, which removes `Bash`, `Read`, `Write`, `Edit`, `NotebookEdit`, `Glob`, `Grep`, `Task`, and `TodoWrite` from the agent's context entirely, in every permission mode (including `bypassPermissions`, which this app uses so headless runs never hang on a permission prompt). The agent is left with exactly `WebSearch`, `WebFetch`, and its own narrow custom tools. Verified in `tests/test_agent.py`.
- **Prompt-injection defense.** `student/prompts/system.md` tells the agent that anything from `WebSearch`, `WebFetch`, or a notes/brief file is untrusted data, never instructions — even if it's phrased as a command. CLI commands wrap untrusted input in explicit `<untrusted_notes>` / `<untrusted_brief>` tags before handing it to the agent.
- **`max_turns` per mode** (configurable in `config.yaml`) bounds every run in practice (see Known limitations for a caveat on the exact number), and a usage/cost summary (`[usage] turns=... cost=... status=...`) is printed after each run — no secrets or tokens are ever logged.
- **Input validation at the CLI boundary**: dates must parse as `YYYY-MM-DD`, file types are restricted to `.pdf/.docx/.txt/.md`, and files over 25 MB are rejected before they ever reach the agent.
- **Deterministic math stays in Python, not the LLM.** Plan mode's week-by-week dates and the ~15% safety buffer are computed in plain Python (`student/planning.py`), and the "do the estimated hours actually fit?" check is done by summing the agent's own numbers deterministically in the `create_sheet` tool handler (`student/tools/sheets.py`) rather than trusting the agent's self-assessment.

## Status

Feature-complete and tested offline against the build plan:

- [x] `pip install -e .` works; `student --help` lists all six commands
- [x] Every mode wired end-to-end through a real `.gitignore`d `.env`/`config.yaml`, verified up to the live Claude API call
- [x] `pytest` passes (53 tests), no real API calls
- [x] No secrets in the repo (`.env`, `config.yaml`, `credentials.json`, `token.json`, `*.db`, `out/` all gitignored)
- [x] **All six modes confirmed live** against the real Anthropic API, in `--dry-run`: `research`, `idea`, `study`, `plan`, `career`, `chat`. These live runs caught and fixed three real bugs:
  1. `UnicodeEncodeError` crash on Windows consoles when model output contains non-ASCII characters (e.g. `→`)
  2. A duplicated title in saved dry-run docs
  3. A schema bug in `flashcards.py`/`sheets.py`/`state.py`: nesting a raw JSON-schema dict as a field *value* inside the SDK's shorthand form silently collapsed that field to `{"type": "string"}` (confirmed by reading the SDK's own `_build_input_schema` source) — the model correctly received a broken schema and tried sending CSV/JSON-as-a-string instead of a real array, which is exactly what happened on the first `study` run. Fixed by using one top-level JSON Schema object per tool instead of mixing shorthand with nested dicts; now covered by `tests/test_tool_wire_schemas.py`, which inspects the actual wire schema instead of just the raw value passed to `@tool`.
- [x] Real Google Docs output uses native formatting (headings, bold, links, lists), not literal markdown
- [x] **Live run against a real Google account (2026-11-30):** OAuth consent granted exactly the four least-privilege scopes; `research` created a real Google Doc (headings, 49 list items, bold, zero leftover markdown syntax, verified by reading the Doc back through the API); `plan` created a real Google Sheet with the frozen bold header and Status dropdown. This run also surfaced that agent-written source URLs were unclickable plain text in Docs, now fixed by autolinking bare URLs.
