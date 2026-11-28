"""Automated daily pull, PDF report generation, and Gmail delivery."""

import argparse
import csv
import json
import os
from datetime import date, datetime, timedelta
from io import BytesIO
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .config import DATA_DIR, MAIL_TO, OUTPUT_CSV
from .gmail_client import get_service, send_pdf_attachment
from .pull import run as pull_reports


def previous_day(now: datetime | None = None) -> date:
    current = now or datetime.now()
    return (current - timedelta(days=1)).date()


def load_yesterday_rows(csv_path: Path, day: date) -> list[dict[str, str]]:
    if not csv_path.exists():
        raise FileNotFoundError(f"Missing transactions CSV: {csv_path}")

    day_iso = day.isoformat()
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    return [
        row
        for row in rows
        if row.get("date") == day_iso
        and not (row.get("category") or "").startswith("Excluded:")
    ]


def money(value: float) -> str:
    return f"Rs {value:,.2f}"


def build_pdf(day: date, rows: list[dict[str, str]]) -> bytes:
    output = BytesIO()
    doc = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=14 * mm,
        leftMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=f"Daily expense report - {day.isoformat()}",
    )
    styles = getSampleStyleSheet()
    story = [
        Paragraph("Daily expense report", styles["Title"]),
        Paragraph(day.strftime("%A, %d %B %Y"), styles["Heading2"]),
        Spacer(1, 5 * mm),
    ]

    amounts = [float(row.get("amount_inr") or 0) for row in rows]
    total = sum(amounts)
    categories: dict[str, float] = {}
    for row in rows:
        category = row.get("category") or "Other / unclear"
        categories[category] = categories.get(category, 0) + float(
            row.get("amount_inr") or 0
        )
    top_category = max(categories, key=categories.get) if categories else "None"

    summary = Table(
        [
            ["Spend", "Transactions", "Average"],
            [money(total), str(len(rows)), money(total / len(rows) if rows else 0)],
            ["Top category", "Largest", ""],
            [top_category, money(max(amounts, default=0)), ""],
        ],
        colWidths=[55 * mm, 55 * mm, 55 * mm],
    )
    summary.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F4F8F7")),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#DDE4E0")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 2), (-1, 2), "Helvetica-Bold"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.extend(
        [summary, Spacer(1, 8 * mm), Paragraph("Expenses", styles["Heading2"])]
    )

    if not rows:
        story.append(
            Paragraph("No expenses recorded for this day.", styles["BodyText"])
        )
    else:
        table_data = [["Date", "Counterparty", "Source", "Category", "Amount (Rs)"]]
        for row in rows:
            table_data.append(
                [
                    row.get("date", ""),
                    row.get("counterparty", "")[:45],
                    row.get("source", "")[:25],
                    row.get("category", "")[:35],
                    f"{float(row.get('amount_inr') or 0):,.2f}",
                ]
            )
        table = Table(
            table_data,
            repeatRows=1,
            colWidths=[22 * mm, 48 * mm, 31 * mm, 42 * mm, 25 * mm],
        )
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0D7377")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F7FAF8")),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [colors.white, colors.HexColor("#F7FAF8")],
                    ),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#DDE4E0")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(table)

    doc.build(story)
    return output.getvalue()


def run(now: datetime | None = None, force: bool = False) -> int:
    day = previous_day(now)
    report_dir = DATA_DIR / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    if os.name != "nt":
        os.chmod(report_dir, 0o700)

    marker = report_dir / f"sent-{day.isoformat()}.json"
    if marker.exists() and not force:
        print(f"Report for {day.isoformat()} was already sent; skipping.")
        return 0

    print(f"Pulling reports for automated delivery of {day.isoformat()}...")
    pull_reports()

    rows = load_yesterday_rows(OUTPUT_CSV, day)
    pdf_bytes = build_pdf(day, rows)
    filename = f"expense-report-{day.isoformat()}.pdf"
    pdf_path = report_dir / filename
    pdf_temp = pdf_path.with_suffix(".pdf.tmp")
    pdf_temp.write_bytes(pdf_bytes)
    if os.name != "nt":
        os.chmod(pdf_temp, 0o600)
    pdf_temp.replace(pdf_path)

    service = get_service()
    message_id = send_pdf_attachment(
        service,
        pdf_bytes,
        filename,
        day.isoformat(),
        recipient=MAIL_TO,
    )
    marker_temp = marker.with_suffix(".json.tmp")
    marker_temp.write_text(
        json.dumps({"day": day.isoformat(), "messageId": message_id}), encoding="utf-8"
    )
    if os.name != "nt":
        os.chmod(marker_temp, 0o600)
    marker_temp.replace(marker)
    print(f"Sent {filename} to Gmail; report saved at {pdf_path}.")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Pull and email yesterday's expense PDF"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Send again even if this day was already sent",
    )
    args = parser.parse_args()
    raise SystemExit(run(force=args.force))


if __name__ == "__main__":
    main()
