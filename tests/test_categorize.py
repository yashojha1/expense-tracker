import pytest

from expense_tracker.categorize import categorize

CASES = [
    ("AMAZON PAY IN GROCERY", "Groceries"),
    ("AMAZON PAY IN UTILITY", "Bills, recharge & utilities"),     # regression: must not fall through to "AMAZON"
    ("AMAZON PAY IN RECHARGE", "Bills, recharge & utilities"),
    ("AMAZON PAY IN FLIGHTS", "Travel & transport"),
    ("AMAZON PAY IN E COMMERCE", "Shopping"),
    ("AMAZON WEB SERVICES", "Subscriptions & digital"),
    ("ZOMATO", "Food & dining"),
    ("SQUARE YARDS", "Rent & property (review)"),
    ("CRED Club", "Excluded: transfers & investments"),
    ("SUNANDA MOTIRAM BHAMARE", "Transfers to people (review)"),
    ("XQZ-9", "Other / unclear"),
]


@pytest.mark.parametrize("counterparty,expected", CASES)
def test_categorize(counterparty, expected):
    assert categorize(counterparty) == expected
