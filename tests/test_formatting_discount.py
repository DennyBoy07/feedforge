"""Formatting + discount tests.

Covers original features C3 (data formatting controls: capitalisation,
price display / currency formatting) and C6 (automatic discount
calculation from price fields, displayed on the image).
"""

import pytest

from feedforge.discount import discount_amount, discount_pct, is_on_sale
from feedforge.formatting import capitalise, format_price

from helpers import make_product


# ------------------------------------------------------------------ prices

def test_format_price_usd():
    assert format_price(19.99, "USD") == "$19.99"
    assert format_price(100, "USD") == "$100.00"
    assert format_price(1299.5, "USD") == "$1,299.50"


def test_format_price_other_currencies():
    assert format_price(19.99, "GBP") == "£19.99"
    assert format_price(19.99, "INR") == "₹19.99"
    assert format_price(1200, "JPY") == "¥1,200"  # JPY: no decimals
    assert format_price(19.99, "EUR") == "19.99 €"  # EUR symbol is a suffix


def test_format_price_defaults_and_bad_input():
    assert format_price(9.5) == "$9.50"  # USD is the default currency
    assert format_price(None) == ""
    assert format_price("not-a-price") == ""
    assert format_price("19.99", "USD") == "$19.99"  # numeric strings work


# ------------------------------------------------------------ capitalisation

@pytest.mark.parametrize(
    "mode,expected",
    [
        ("title", "Wireless Headphones"),
        ("upper", "WIRELESS HEADPHONES"),
        ("lower", "wireless headphones"),
        ("first", "Wireless headphones"),
    ],
)
def test_capitalise_modes(mode, expected):
    assert capitalise("wireless headphones", mode) == expected


def test_capitalise_sentence_mode():
    result = capitalise("free delivery. fast shipping. order now", "sentence")
    assert result == "Free delivery. Fast shipping. Order now"


def test_capitalise_empty_and_none():
    assert capitalise("", "title") == ""
    assert capitalise(None, "upper") == ""


# ---------------------------------------------------------------- discounts

def test_discount_pct():
    assert discount_pct(100, 75) == pytest.approx(25.0)
    assert discount_pct(129.99, 89.99) == pytest.approx(30.8, abs=0.1)
    assert discount_pct(50, 50) is None  # no discount when prices are equal
    assert discount_pct(50, 60) is None  # "sale" above list price is not a sale
    assert discount_pct(0, 0) is None
    assert discount_pct(None, 10) is None
    assert discount_pct(100, None) is None
    assert discount_pct("100", "75") == pytest.approx(25.0)  # strings accepted


def test_discount_amount():
    assert discount_amount(100, 75) == pytest.approx(25.0)
    assert discount_amount(129.99, 89.99) == pytest.approx(40.0)
    assert discount_amount(50, 50) is None
    assert discount_amount(None, 10) is None


def test_is_on_sale():
    assert is_on_sale(make_product()) is True
    assert is_on_sale(make_product(sale_price=None)) is False
    assert is_on_sale(make_product(sale_price=129.99)) is False
    assert is_on_sale(make_product(sale_price=200.0)) is False
    assert is_on_sale(make_product(price=None)) is False
    assert is_on_sale({}) is False
    assert is_on_sale(None) is False
