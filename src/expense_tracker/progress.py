"""Poll data/progress.json written by expense-pull and print updates."""

import json
import time

from .config import PROGRESS_FILE


def main(interval: float = 3.0) -> None:
    print(f"Watching {PROGRESS_FILE.name} every {interval:g}s. Ctrl+C to stop.")
    last = None
    try:
        while True:
            if PROGRESS_FILE.exists():
                try:
                    p = json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))
                except json.JSONDecodeError:
                    time.sleep(interval)  # file was being written; try again
                    continue
                key = (p["state"], p["done"])
                if key != last:
                    pct = 100 * p["done"] / p["total"] if p["total"] else 0
                    print(
                        f"{p['state']:8} {p['done']:>5}/{p['total']} ({pct:5.1f}%)"
                        f"  failed {p['failed']}  elapsed {p['elapsed_s']}s",
                        flush=True,
                    )
                    last = key
                if p["state"] == "done":
                    return
            elif last is None:
                print("Waiting for expense-pull to start...", flush=True)
                last = "waiting"
            time.sleep(interval)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
