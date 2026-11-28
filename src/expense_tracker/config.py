"""Reusable paths and settings. No Google imports are required by this module."""

import os
from pathlib import Path


def _path(value: str | None, default: Path) -> Path:
    return Path(value).expanduser().resolve() if value else default.resolve()


ROOT = _path(os.getenv("EXPENSE_TRACKER_ROOT"), Path(__file__).resolve().parents[2])
DATA_DIR = _path(os.getenv("EXPENSE_TRACKER_DATA_DIR"), ROOT / "data")
OUTPUT_CSV = _path(
    os.getenv("EXPENSE_TRACKER_OUTPUT_CSV"), DATA_DIR / "transactions.csv"
)
WEB_PUBLIC_CSV = _path(
    os.getenv("EXPENSE_TRACKER_WEB_CSV"), ROOT / "web" / "public" / "transactions.csv"
)
RULES_FILE = _path(
    os.getenv("EXPENSE_TRACKER_RULES_FILE"), ROOT / "config" / "categories.json"
)

CREDENTIALS_FILE = _path(
    os.getenv("EXPENSE_TRACKER_CREDENTIALS"), ROOT / "credentials.json"
)
TOKEN_FILE = _path(os.getenv("EXPENSE_TRACKER_TOKEN"), ROOT / "token.json")

SCOPES = (
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
)

SUBJECTS_ENV = os.getenv("EXPENSE_TRACKER_GMAIL_SUBJECTS")
SUBJECTS = (
    tuple(subject.strip() for subject in SUBJECTS_ENV.split("||") if subject.strip())
    if SUBJECTS_ENV
    else (
        "A payment was made using your Credit Card",
        "You have done a UPI txn",
        "Transaction alert for your ICICI Bank Credit Card",
        "Alert for transaction through ICICI Bank iMobile",
    )
)
START_DATE = os.getenv("EXPENSE_TRACKER_START_DATE", "2026/01/01")
PROGRESS_FILE = _path(
    os.getenv("EXPENSE_TRACKER_PROGRESS_FILE"), DATA_DIR / "progress.json"
)

# Optional. When unset, Gmail sends to the authenticated account.
MAIL_TO = os.getenv("EXPENSE_TRACKER_MAIL_TO") or None
