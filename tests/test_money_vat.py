"""Rounding, reading amounts and VAT."""

from decimal import Decimal as D

import pytest

from taxcalc.money import format_amount, parse_amount, parse_percent, to_grosz, to_zloty
from taxcalc.vat import add_vat, remove_vat


def test_rounding_goes_half_up():
    assert to_grosz(D("147.485")) == D("147.49")
    assert to_zloty(D("12693.50")) == 12694


def test_amounts_are_read_and_printed():
    assert parse_amount("8000,5") == parse_amount("8000.50") == D("8000.5")
    assert parse_percent("1,5") == D("0.015")
    assert format_amount(D("-5783.9")) == "-5783,90 zł"


@pytest.mark.parametrize("text", ["", "abc", "-5", "1e5", "NaN", "1,234", "1.2.3", "99999999", "٣"])
def test_bad_amounts(text):
    with pytest.raises(ValueError):
        parse_amount(text)


@pytest.mark.parametrize("text", ["-1", "100,1", "x", ""])
def test_bad_percents(text):
    with pytest.raises(ValueError):
        parse_percent(text)


@pytest.mark.parametrize(
    "rate, added, removed", [(23, "23", "18.70"), (8, "8", "7.41"), (5, "5", "4.76"), (0, "0", "0")]
)
def test_vat_both_ways(rate, added, removed):
    assert add_vat(D(100), rate).vat == D(added)
    result = remove_vat(D(100), rate)
    assert result.vat == D(removed) and result.net + result.vat == result.gross == 100


def test_vat_rounding_and_errors():
    assert remove_vat(D("99.99"), 23).net == D("81.29")
    with pytest.raises(ValueError):
        add_vat(D(100), 22)
    with pytest.raises(ValueError):
        remove_vat(D(-1), 23)
