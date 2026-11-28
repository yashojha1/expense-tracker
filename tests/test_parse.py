"""Snippets below are copied from real alert emails (identifying details trimmed)."""
from expense_tracker.parse import build_row, parse_amount, parse_source


def test_icici_card_purchase():
    snippet = ("Dear Customer, Your ICICI Bank Credit Card XX1000 has been used for a transaction of INR 1467.00 "
               "on Apr 08, 2026 at 06:47:14. Info: AMAZON PAY IN GROCERY. The Available Credit Limit on your card is INR")
    row = build_row("m1", "Transaction alert for your ICICI Bank Credit Card", snippet, "1775654251000")
    assert row["amount_inr"] == "1467.00"
    assert row["date"] == "2026-04-08"
    assert row["counterparty"] == "AMAZON PAY IN GROCERY"
    assert row["source"] == "ICICI CC XX1000"
    assert row["category"] == "Groceries"


def test_hdfc_card_purchase_with_space_after_rs():
    snippet = ("Greetings from HDFC Bank. We would like to inform you that Rs. 700.00 has been debited from your "
               "HDFC Bank Credit Card ending 8162 towards Manipal Hospitals Pvt on 26 Nov, 2026 at 09:43:")
    row = build_row("m2", "A payment was made using your Credit Card", snippet, "0")
    assert row["amount_inr"] == "700.00"
    assert row["date"] == "2026-11-26"
    assert row["counterparty"] == "Manipal Hospitals Pvt"
    assert row["source"] == "HDFC CC 8162"
    assert row["category"] == "Health & medical"


def test_upi_payee_in_brackets():
    snippet = ("Greetings from HDFC Bank! Rs.218.00 is debited from your account ending 2194 towards VPA "
               "****************load@apl (Amazon Pay) on 25-11-26. UPI transaction reference no.: 632971040445.")
    row = build_row("m3", "You have done a UPI txn. Check details!", snippet, "0")
    assert row["amount_inr"] == "218.00"
    assert row["date"] == "2026-11-25"
    assert row["counterparty"] == "Amazon Pay"
    assert row["source"] == "HDFC A/c 2194"
    assert row["subject_type"] == "upi_debit"


def test_upi_cred_payment_is_excluded():
    snippet = ("Greetings from HDFC Bank. Rs.85646.00 has been debited from account 2194 to VPA "
               "cred.club@axisb CRED Club on 30-03-26. Your UPI transaction reference number is 645512970482.")
    row = build_row("m4", "You have done a UPI txn. Check details!", snippet, "0")
    assert row["amount_inr"] == "85646.00"
    assert row["counterparty"] == "CRED Club"
    assert row["date"] == "2026-03-30"
    assert row["category"] == "Excluded: transfers & investments"


def test_imobile_transfer_uses_email_date_and_account_suffix():
    snippet = ("Dear Customer, You have successfully made a UPI payment of ₹11128 using the iMobile app to "
               "SUNANDA MOTIRAM BHAMARE. The payment was initiated from your ICICI bank account XXXXXXXX3330 through")
    row = build_row("m5", "Alert for transaction through ICICI Bank iMobile", snippet, "1793001393000")
    assert row["amount_inr"] == "11128.00"
    assert row["counterparty"] == "SUNANDA MOTIRAM BHAMARE"
    assert row["date"] == "2026-10-26"            # no date in snippet, so the email date is used
    assert row["source"] == "ICICI A/c 3330"
    assert row["category"] == "Transfers to people (review)"


def test_amount_and_source_edge_cases():
    assert parse_amount("Rs.1,20,000.50 debited") == 120000.50
    assert parse_amount("nothing here") is None
    assert parse_source("account 2194") == "HDFC A/c 2194"    # card suffix must not be mistaken for an account
    assert parse_source("Credit Card ending 8162") == "HDFC CC 8162"
