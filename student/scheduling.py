from __future__ import annotations

import platform
import sys
from pathlib import Path


def _student_executable() -> Path:
    venv_bin_dir = Path(sys.executable).parent
    name = "student.exe" if platform.system() == "Windows" else "student"
    return venv_bin_dir / name


def get_schedule_instructions(project_dir: Path | None = None) -> str:
    """Detect the OS and return copy-pasteable steps to run `student career
    --send` every Monday at 8:00am MYT (Asia/Kuala_Lumpur)."""
    project_dir = project_dir or Path.cwd()
    student_exe = _student_executable()
    system = platform.system()

    if system == "Windows":
        return (
            "Schedule the weekly career briefing (Windows Task Scheduler):\n"
            "1. Open Task Scheduler -> Create Basic Task.\n"
            "2. Name: 'Student Career Briefing'. Trigger: Weekly, every Monday, 8:00:00 AM\n"
            "   (make sure your system clock's timezone matches Asia/Kuala_Lumpur, or offset "
            "the trigger time to match MYT in your local timezone).\n"
            "3. Action: Start a program.\n"
            f"   Program/script: {student_exe}\n"
            "   Add arguments: career --send\n"
            f"   Start in: {project_dir}\n"
            "4. Finish. Optionally, in the task's Properties, check 'Run whether user is "
            "logged on or not' so it runs even if you're not signed in.\n"
        )

    cron_line = f"0 8 * * 1 cd {project_dir} && {student_exe} career --send"
    return (
        "Schedule the weekly career briefing (cron, macOS/Linux):\n"
        "1. Run: crontab -e\n"
        "2. Add this line (adjust if your system clock isn't already set to "
        "Asia/Kuala_Lumpur):\n"
        f"   {cron_line}\n"
        "3. Save and exit, then run `crontab -l` to confirm it's registered.\n"
    )
