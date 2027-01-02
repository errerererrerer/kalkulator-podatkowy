"""Tests of the text bridge used by the phone app."""

import json
from decimal import InvalidOperation
from unittest.mock import patch

import pytest

from taxcalc.api import business_result, contract_result, years_result
from taxcalc.bridge import HANDLERS, answer


def _answer(kind, data):
    return json.loads(answer(kind, json.dumps(data)))


def _error(kind, body):
    return json.loads(answer(kind, body))["error"]


def test_contract_returns_the_api_result():
    data = {"kind": "employment", "amounts": ["8000"], "year": 2027}
    result = _answer("contract", data)
    assert result["months"][0]["net"] == "5783.91"
    assert result == contract_result(data)


def test_contract_without_a_year_uses_the_newest():
    result = _answer("contract", {"kind": "employment", "amounts": ["8000"]})
    assert result["year"] == 2027
    assert result["months"][0]["net"] == "5783.91"


def test_business_returns_the_api_result():
    data = {"amounts": [15000], "year": 2027, "costs": 1000}
    result = _answer("business", data)
    assert result["scale"]["year"]["net"] == "112190.48"
    assert result == business_result(data)


def test_vat_returns_the_converted_amounts():
    expected = {"net": "100.00", "vat": "23.00", "gross": "123.00", "rate": 23}
    assert _answer("vat", {"amount": 100}) == expected


def test_fractions_are_read_exactly():
    assert json.loads(answer("vat", '{"amount": 0.29}'))["net"] == "0.29"


@pytest.mark.parametrize("body", ["", "{}", "not json"])
def test_years_ignores_the_body(body):
    result = json.loads(answer("years", body))
    assert result == {"years": [2025, 2026, 2027], "default": 2027}
    assert result == years_result()


@pytest.mark.parametrize("body", ["", "{", "[]", "[" * 60000, '{"amount": ' + "1" * 5000 + "}"])
def test_bad_json_is_a_bad_request(body):
    assert _error("vat", body)["code"] == "bad_request"


def test_number_beyond_the_decimal_range_is_a_bad_request():
    error = _error("vat", '{"amount": 1e9999999999999999999}')
    assert error == {"code": "bad_request", "message": "JSON number out of range"}


def test_unknown_field_is_a_bad_request():
    error = _error("vat", '{"amount": 100, "colour": 1}')
    assert error == {"code": "bad_request", "message": "colour: unknown field"}


@pytest.mark.parametrize("kind", ["", "health", "Contract"])
def test_unknown_kind_is_a_bad_request(kind):
    assert _error(kind, "{}") == {"code": "bad_request", "message": f"{kind}: unknown kind"}


def test_year_without_rates_is_an_invalid_value():
    body = json.dumps({"kind": "employment", "amounts": ["8000"], "year": 2024})
    assert _error("contract", body) == {
        "code": "invalid_value",
        "message": "Brak stawek na rok 2024. Dostępne lata: 2025, 2026, 2027.",
    }


def test_wrong_amount_keeps_the_polish_message():
    body = json.dumps({"kind": "employment", "amounts": ["abc"]})
    assert _error("contract", body) == {
        "code": "invalid_value",
        "message": "„abc” to nie jest poprawna kwota. Przykład: 8000 albo 8000,50.",
    }


@pytest.mark.parametrize("error", [InvalidOperation, RecursionError])
def test_arithmetic_failure_stays_inside(error):
    def fail(_data):
        raise error

    with patch.dict(HANDLERS, {"vat": fail}):
        assert _error("vat", "{}") == {
            "code": "invalid_value",
            "message": "Calculation out of range",
        }
