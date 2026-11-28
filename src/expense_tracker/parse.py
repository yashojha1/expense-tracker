"""Parse bank alert snippets into transaction rows.

Pure functions with no Google imports, so they can be tested without credentials.
Each function is written against real snippet wording from HDFC and ICICI alerts;
see tests/test_parse.py for examples.
"""
import re
from datetime import datetime, timezone

from .categorize import categorize

_AMOUNT = re.compile(r"(?:Rs\.?\s?|INR\s?|₹)([\d,]+(?:\.\d+)?)")
_DATE_DASH = re.compile(r"on (\d{2}-\d{2}-\d{2})\b")            # UPI: "on 25-11-26"
_DATE_DAY_MONTH = re.compile(r"on (\d{1,2} [A-Za-z]{3}),? (\d{4})")  # HDFC: "on 26 Nov, 2026"
_DATE_MONTH_DAY = re.compile(r"on ([A-Za-z]{3} \d{1,2}),? (\d{4})")  # ICICI: "on Nov 26, 2026"
_TOWARDS = re.compile(r"towards (.+?) on \d")                    # HDFC card purchase
_VPA_NAME = re.compile(r"VPA \S+ \(?(.+?)\)? on \d")             # UPI payee, with or without brackets
_INFO = re.compile(r"Info: (.+?)\.")                             # ICICI card purchase
_IMOBILE_TO = re.compile(r"UPI payment of ₹[\d,.]+ .*? to (.+?)\.")
_HDFC_CARD = re.compile(r"Credit Card ending (\d{4})")
_HDFC_ACCOUNT = re.compile(r"account (?:ending )?(\d{4})")
_ICICI_ACCOUNT = re.compile(r"X{6,}(\d{4})")
_ICICI_CARD = re.compile(r"Card XX(\d{4})")


def subject_type(subject: str) -> str:
    if subject.startswith("You have done a UPI"):
        return "upi_debit"
    if subject.startswith("Alert for transaction through ICICI"):
        return "imobile_upi"
    return "card_purchase_alert"


def parse_amount(text: str) -> float | None:
    m = _AMOUNT.search(text)
    return float(m.group(1).replace(",", "")) if m else None


def parse_date(text: str, internal_ms: str | int) -> str:
    """Transaction date from the snippet, falling back to the email's received time (UTC)."""
    if m := _DATE_DASH.search(text):
        return datetime.strptime(m.group(1), "%d-%m-%y").date().isoformat()
    if m := _DATE_DAY_MONTH.search(text):
        return datetime.strptime(f"{m.group(1)} {m.group(2)}", "%d %b %Y").date().isoformat()
    if m := _DATE_MONTH_DAY.search(text):
        return datetime.strptime(f"{m.group(1)} {m.group(2)}", "%b %d %Y").date().isoformat()
    return datetime.fromtimestamp(int(internal_ms) / 1000, tz=timezone.utc).date().isoformat()


def parse_counterparty(text: str) -> str:
    # UPI alerts also contain "towards VPA ...", so the VPA pattern must be tried before "towards"
    for pattern in (_VPA_NAME, _TOWARDS, _INFO, _IMOBILE_TO):
        if m := pattern.search(text):
            return m.group(1).strip()
    return "UNPARSED"


def parse_source(text: str) -> str:
    if m := _HDFC_CARD.search(text):
        return f"HDFC CC {m.group(1)}"
    if m := _HDFC_ACCOUNT.search(text):
        return f"HDFC A/c {m.group(1)}"
    if m := _ICICI_ACCOUNT.search(text):          # check before the card pattern
        return f"ICICI A/c {m.group(1)}"
    if m := _ICICI_CARD.search(text):
        return f"ICICI CC XX{m.group(1)}"
    return ""


def build_row(message_id: str, subject: str, snippet: str, internal_ms: str | int) -> dict:
    amount = parse_amount(snippet)
    counterparty = parse_counterparty(snippet)
    return {
        "date": parse_date(snippet, internal_ms),
        "subject_type": subject_type(subject),
        "amount_inr": "" if amount is None else f"{amount:.2f}",
        "counterparty": counterparty,
        "source": parse_source(snippet),
        "category": categorize(counterparty),
        "message_id": message_id,
        "snippet": snippet,
    }
