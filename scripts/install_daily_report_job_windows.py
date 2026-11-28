"""Install a Windows Task Scheduler job for the automated daily report."""

import argparse
import os
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
PYTHON = PROJECT / ".venv" / "Scripts" / "python.exe"
TASK_NAME = "ExpenseTracker-DailyReport"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--hour", default="06:00", help="24-hour time, for example 06:30"
    )
    parser.add_argument("--recipient", default=os.getenv("EXPENSE_TRACKER_MAIL_TO"))
    args = parser.parse_args()

    if sys.platform != "win32":
        raise SystemExit("This installer must run on Windows.")
    if not PYTHON.exists():
        raise SystemExit(
            f"Virtual environment Python not found: {PYTHON}. Run uv sync first."
        )

    log_dir = PROJECT / "data" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    wrapper = PROJECT / "scripts" / "run_daily_report_windows.cmd"
    lines = ["@echo off", f'cd /d "{PROJECT}"']
    if args.recipient:
        lines.append(f'set "EXPENSE_TRACKER_MAIL_TO={args.recipient}"')
    lines.extend(
        [
            f'"{PYTHON}" -m expense_tracker.automate >> "{log_dir / "daily-report.log"}" 2>&1',
            "exit /b %ERRORLEVEL%",
        ]
    )
    wrapper.write_text("\r\n".join(lines) + "\r\n", encoding="utf-8")

    create = subprocess.run(
        [
            "schtasks",
            "/Create",
            "/TN",
            TASK_NAME,
            "/SC",
            "DAILY",
            "/ST",
            args.hour,
            "/TR",
            f'"{wrapper}"',
            "/RL",
            "LIMITED",
            "/F",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if create.returncode != 0:
        raise SystemExit(create.stderr.strip() or create.stdout.strip())

    print(f"Installed Windows scheduled task: {TASK_NAME}")
    print(f"Schedule: every day at {args.hour}")


if __name__ == "__main__":
    main()
