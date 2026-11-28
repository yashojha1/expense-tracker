"""Install a macOS launchd job for the automated daily expense report."""

import argparse
import os
import plistlib
import subprocess
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
PYTHON = PROJECT / ".venv" / "bin" / "python"
AGENT_DIR = Path.home() / "Library" / "LaunchAgents"
PLIST = AGENT_DIR / "com.expense-tracker.daily-report.plist"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hour", type=int, default=6, choices=range(24))
    parser.add_argument("--minute", type=int, default=0, choices=range(60))
    parser.add_argument("--recipient", default=os.getenv("EXPENSE_TRACKER_MAIL_TO"))
    args = parser.parse_args()

    if not PYTHON.exists():
        raise SystemExit(
            f"Virtual environment Python not found: {PYTHON}. Run uv sync first."
        )

    AGENT_DIR.mkdir(parents=True, exist_ok=True)
    log_dir = PROJECT / "data" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    environment = {
        "PYTHONUNBUFFERED": "1",
        "EXPENSE_TRACKER_ROOT": str(PROJECT),
    }
    if args.recipient:
        environment["EXPENSE_TRACKER_MAIL_TO"] = args.recipient

    config = {
        "Label": "com.expense-tracker.daily-report",
        "ProgramArguments": [
            str(PYTHON),
            "-m",
            "expense_tracker.automate",
            "--force",
        ],
        "WorkingDirectory": str(PROJECT),
        "EnvironmentVariables": environment,
        "StartCalendarInterval": {"Hour": args.hour, "Minute": args.minute},
        "StandardOutPath": str(log_dir / "daily-report.log"),
        "StandardErrorPath": str(log_dir / "daily-report.log"),
        "RunAtLoad": True,
    }

    uid = subprocess.check_output(["id", "-u"], text=True).strip()
    subprocess.run(
        ["launchctl", "bootout", f"gui/{uid}", str(PLIST)],
        capture_output=True,
        check=False,
    )
    with PLIST.open("wb") as handle:
        plistlib.dump(config, handle)
    subprocess.run(["launchctl", "bootstrap", f"gui/{uid}", str(PLIST)], check=True)
    print(f"Installed and loaded {PLIST}")
    print(f"Schedule: every day at {args.hour:02d}:{args.minute:02d}")


if __name__ == "__main__":
    main()
