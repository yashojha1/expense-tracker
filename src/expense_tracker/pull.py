"""CLI: pull bank alerts from Gmail and write transactions.csv.

The CSV is written twice: to data/ for your records, and to web/public/ so the
web app loads it automatically in development.
"""

import csv
import json
import os
import time

from .config import DATA_DIR, OUTPUT_CSV, PROGRESS_FILE, SUBJECTS, WEB_PUBLIC_CSV
from .gmail_client import (
    GMAIL_METADATA_BATCH_SIZE,
    fetch_messages,
    get_service,
    list_message_ids,
)
from .parse import build_row

FIELDS = [
    "date",
    "subject_type",
    "amount_inr",
    "counterparty",
    "source",
    "category",
    "message_id",
    "snippet",
]


def write_progress(
    done: int, total: int, failed: int, start: float, state: str
) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    if os.name != "nt":
        os.chmod(DATA_DIR, 0o700)
    PROGRESS_FILE.parent.mkdir(parents=True, exist_ok=True)
    temp = PROGRESS_FILE.with_suffix(PROGRESS_FILE.suffix + ".tmp")
    temp.write_text(
        json.dumps(
            {
                "state": state,
                "done": done,
                "total": total,
                "failed": failed,
                "elapsed_s": round(time.time() - start, 1),
            }
        ),
        encoding="utf-8",
    )
    if os.name != "nt":
        os.chmod(temp, 0o600)
    os.replace(temp, PROGRESS_FILE)


def _write_csv_atomic(path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    if os.name != "nt":
        os.chmod(temp, 0o600)
    os.replace(temp, path)


def _load_existing_rows(path) -> tuple[list[dict], set[str]]:
    if not path.exists():
        return [], set()

    with path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return rows, {row["message_id"] for row in rows if row.get("message_id")}


def run() -> int:
    service = get_service()

    existing_rows, existing_ids = _load_existing_rows(OUTPUT_CSV)

    found: dict[str, str] = {}
    for subject in SUBJECTS:
        for message_id in list_message_ids(service, subject):
            if message_id not in existing_ids:
                found.setdefault(message_id, subject)
    print(f"Found {len(found)} new alert emails.")

    rows = list(existing_rows)

    failed: list[tuple[str, Exception]] = []
    total = len(found)
    start = time.time()
    write_progress(0, total, 0, start, "running")

    done = 0
    items = list(found.items())
    for offset in range(0, total, GMAIL_METADATA_BATCH_SIZE):
        batch = dict(items[offset : offset + GMAIL_METADATA_BATCH_SIZE])
        messages, batch_failures = fetch_messages(service, batch)
        failed.extend(batch_failures)
        for message_id, msg in messages.items():
            try:
                rows.append(
                    build_row(
                        message_id,
                        found[message_id],
                        msg.get("snippet", ""),
                        msg.get("internalDate", "0"),
                    )
                )
            except (KeyError, TypeError, ValueError, OverflowError) as exc:
                failed.append((message_id, exc))
        done += len(batch)
        write_progress(done, total, len(failed), start, "running")

    write_progress(total, total, len(failed), start, "done")

    rows.sort(key=lambda r: (r["date"], r["message_id"]))

    for path in (OUTPUT_CSV, WEB_PUBLIC_CSV):
        _write_csv_atomic(path, rows)

    unparsed = sum(
        1 for r in rows if not r["amount_inr"] or r["counterparty"] == "UNPARSED"
    )
    print(f"Wrote {len(rows)} rows to {OUTPUT_CSV} (copied to {WEB_PUBLIC_CSV}).")
    print(f"Rows needing a look (unparsed amount or payee): {unparsed}.")
    for message_id, exc in failed:
        print(f"  failed to fetch {message_id}: {exc}")
    return 0


def main() -> None:
    raise SystemExit(run())


if __name__ == "__main__":
    main()
