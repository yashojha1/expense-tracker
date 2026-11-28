from datetime import datetime

from expense_tracker.automate import build_pdf, load_yesterday_rows, previous_day


def test_previous_day_is_calendar_day_before():
    assert previous_day(datetime(2026, 3, 1, 6, 0)).isoformat() == "2026-02-28"


def test_load_yesterday_rows_filters_date_and_excluded(tmp_path):
    csv_path = tmp_path / "transactions.csv"
    csv_path.write_text(
        "date,amount_inr,category,counterparty\n"
        "2026-11-25,100.00,Groceries,Shop\n"
        "2026-11-25,50.00,Excluded: transfers,Transfer\n"
        "2026-11-24,75.00,Food,Diner\n",
        encoding="utf-8",
    )

    rows = load_yesterday_rows(csv_path, previous_day(datetime(2026, 11, 26, 6, 0)))

    assert len(rows) == 1
    assert rows[0]["counterparty"] == "Shop"


def test_build_pdf_returns_pdf_bytes():
    pdf = build_pdf(
        previous_day(datetime(2026, 11, 26, 6, 0)),
        [
            {
                "date": "2026-11-25",
                "amount_inr": "100.00",
                "counterparty": "Shop",
                "source": "HDFC CC",
                "category": "Groceries",
            }
        ],
    )
    assert pdf.startswith(b"%PDF-")
