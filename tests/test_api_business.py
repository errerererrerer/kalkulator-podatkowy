"""Business, VAT and available-year API results."""

import re

import pytest

from taxcalc import api
from taxcalc.api import RequestError
from taxcalc.rates import available_years

AMOUNT_KEYS = {"revenue", "costs", "social", "health", "tax", "net"}


def business_request(**options):
    """Build a valid business request with one override."""
    data = {"amounts": [15000], "year": 2027, "costs": 1000}
    data.update(options)
    return data


def test_business_result_has_yearly_and_average_forms():
    result = api.business_result(business_request())

    assert set(result) == {"year", "social", "scale", "flat"}
    assert result["year"] == 2027
    assert result["social"] == "full"
    assert set(result["scale"]) == {"year", "month"}
    assert set(result["flat"]) == {"year", "month"}
    assert set(result["scale"]["year"]) == AMOUNT_KEYS
    assert set(result["scale"]["month"]) == AMOUNT_KEYS
    assert result["scale"]["year"] == {
        "revenue": "180000.00",
        "costs": "12000.00",
        "social": "24625.80",
        "health": "12903.72",
        "tax": "18280.00",
        "net": "112190.48",
    }
    assert result["flat"]["year"] == {
        "revenue": "180000.00",
        "costs": "12000.00",
        "social": "24625.80",
        "health": "7025.28",
        "tax": "25906.00",
        "net": "110442.92",
    }
    assert result["scale"]["month"] == {
        "revenue": "15000.00",
        "costs": "1000.00",
        "social": "2052.15",
        "health": "1075.31",
        "tax": "1523.33",
        "net": "9349.21",
    }
    assert result["flat"]["month"] == {
        "revenue": "15000.00",
        "costs": "1000.00",
        "social": "2052.15",
        "health": "585.44",
        "tax": "2158.83",
        "net": "9203.58",
    }


def test_business_from_net_uses_a_separate_revenue_for_each_form():
    result = api.business_result(business_request(amounts=[10000], from_net=True))

    assert result["scale"]["year"]["revenue"] == "193236.84"
    assert result["scale"]["month"]["revenue"] == "16103.07"
    assert result["flat"]["year"]["revenue"] == "192407.16"
    assert result["flat"]["month"]["revenue"] == "16033.93"


@pytest.mark.parametrize(
    "social, scale_net, flat_net, social_amount",
    [
        ("preferential", "123393.28", "125069.04", "5638.20"),
        ("start_relief", "126720.00", "129412.00", "0.00"),
    ],
)
def test_business_social_plan_names(social, scale_net, flat_net, social_amount):
    result = api.business_result(business_request(social=social))

    assert result["social"] == social
    assert result["scale"]["year"]["net"] == scale_net
    assert result["flat"]["year"]["net"] == flat_net
    assert result["scale"]["year"]["social"] == social_amount


def test_business_accepts_twelve_monthly_amounts():
    one_amount = api.business_result(business_request())
    twelve_amounts = api.business_result(business_request(amounts=[15000] * 12))

    assert twelve_amounts == one_amount


def test_business_default_year_is_the_last_available_year():
    result = api.business_result({"amounts": [15000]})

    assert result["year"] == available_years()[-1]


@pytest.mark.parametrize(
    "data, expected",
    [
        (
            {"amount": 100},
            {"net": "100.00", "vat": "23.00", "gross": "123.00", "rate": 23},
        ),
        (
            {"amount": 100, "rate": 8, "from_gross": True},
            {"net": "92.59", "vat": "7.41", "gross": "100.00", "rate": 8},
        ),
    ],
)
def test_vat_result_converts_in_both_directions(data, expected):
    assert api.vat_result(data) == expected


def test_years_result_returns_available_years_and_default():
    years = available_years()

    assert api.years_result() == {"years": years, "default": years[-1]}


@pytest.mark.parametrize(
    "data, field",
    [
        ({}, "amounts"),
        (business_request(cost=100), "cost"),
        (business_request(social="other"), "social"),
        (business_request(amounts=[15000] * 12, from_net=True), "amounts"),
        (business_request(amounts="15000"), "amounts"),
        (business_request(amounts=[True]), "amounts"),
        (business_request(amounts=[15000.0]), "amounts"),
        (business_request(year="2027"), "year"),
        (business_request(year=True), "year"),
        (business_request(costs=True), "costs"),
        (business_request(from_net=1), "from_net"),
        (business_request(labour_fund=1), "labour_fund"),
    ],
)
def test_business_request_errors_name_the_field(data, field):
    with pytest.raises(RequestError, match=rf"^{re.escape(field)}:"):
        api.business_result(data)


@pytest.mark.parametrize(
    "data, field",
    [
        ({}, "amount"),
        ({"amount": 100, "unknown": 1}, "unknown"),
        ({"amount": True}, "amount"),
        ({"amount": 100.0}, "amount"),
        ({"amount": 100, "rate": "23"}, "rate"),
        ({"amount": 100, "rate": True}, "rate"),
        ({"amount": 100, "from_gross": 1}, "from_gross"),
    ],
)
def test_vat_request_errors_name_the_field(data, field):
    with pytest.raises(RequestError, match=rf"^{re.escape(field)}:"):
        api.vat_result(data)


@pytest.mark.parametrize(
    "data",
    [
        business_request(amounts=[15000, 16000]),
        business_request(year=2024),
        business_request(amounts=[200000]),
    ],
)
def test_business_existing_value_errors_are_not_request_errors(data):
    with pytest.raises(ValueError) as error:
        api.business_result(data)
    assert error.type is ValueError


def test_vat_existing_value_error_is_not_a_request_error():
    with pytest.raises(ValueError) as error:
        api.vat_result({"amount": 100, "rate": 22})
    assert error.type is ValueError
