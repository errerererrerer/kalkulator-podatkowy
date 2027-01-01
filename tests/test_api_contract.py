"""Contract API results and request validation."""

import re
from decimal import Decimal as D

import pytest

from taxcalc.api import RequestError, contract_result, money
from taxcalc.rates import available_years

MONTH_KEYS = {
    "gross",
    "pension",
    "disability",
    "sickness",
    "health",
    "tax",
    "net",
    "employer_cost",
    "exempt",
    "author_costs",
    "other_costs",
    "employee_savings",
    "employer_savings",
}


def request(**options):
    """Build a valid employment request with one overrides."""
    data = {"kind": "employment", "amounts": [8000], "year": 2027}
    data.update(options)
    return data


def test_money_uses_grosze_and_a_decimal_point():
    assert money(D("8000")) == "8000.00"
    assert money(D("123.455")) == "123.46"


def test_employment_result_has_month_total_and_settlement():
    result = contract_result(request())
    month = result["months"][0]
    assert set(month) == MONTH_KEYS
    assert set(result["total"]) == MONTH_KEYS
    assert len(result["months"]) == 12
    assert result["kind"] == "employment"
    assert result["year"] == 2027
    assert (month["pension"], month["health"], month["tax"]) == (
        "780.80",
        "621.29",
        "498.00",
    )
    assert (month["net"], month["employer_cost"]) == ("5783.91", "9638.40")
    assert (result["total"]["net"], result["total"]["tax"]) == (
        "69406.92",
        "5976.00",
    )
    assert result["settlement"] == {
        "income": "79838.00",
        "tax_due": "5981.00",
        "advances": "5976.00",
        "difference": "5.00",
    }


def test_default_year_is_the_last_available_year():
    result = contract_result({"kind": "employment", "amounts": [8000]})
    assert result["year"] == available_years()[-1]


@pytest.mark.parametrize(
    "options, expected",
    [
        ({"commuting": True, "reduction": "150"}, {"net": "5639.91"}),
        ({"author_percent": "50"}, {"net": "5990.91", "author_costs": "1725.80"}),
        ({"relief_months": 12}, {"net": "6281.91", "exempt": "8000.00"}),
        (
            {
                "savings": {
                    "plan": "ppk",
                    "employee_percent": "2",
                    "employer_percent": "1.5",
                }
            },
            {
                "net": "5608.91",
                "employee_savings": "160.00",
                "employer_savings": "120.00",
            },
        ),
        ({"labour_fund": False}, {"employer_cost": "9434.40"}),
    ],
)
def test_employment_options(options, expected):
    month = contract_result(request(**options))["months"][0]
    for field, value in expected.items():
        assert month[field] == value


def test_from_net_uses_the_existing_inverse_calculation():
    result = contract_result(request(amounts=[6000], from_net=True))
    assert result["months"][0]["gross"] == "8317.21"
    assert result["months"][0]["net"] == "6000.00"


def test_low_rate_only_and_a_zero_month():
    low_rate = contract_result(request(amounts=[15000], low_rate_only=True))
    assert low_rate["total"]["net"] == "126666.96"
    assert low_rate["settlement"]["difference"] == "6467.00"

    zero_last = contract_result(request(amounts=[8000] * 11 + [0]))
    assert zero_last["months"][-1] == {key: "0.00" for key in MONTH_KEYS}
    assert zero_last["total"]["net"] == "63623.01"
    assert zero_last["settlement"]["difference"] == "-296.00"


@pytest.mark.parametrize(
    "kind, options, expected",
    [
        ("mandate", {}, {"net": "3812.19"}),
        ("mandate", {"insurance": "health_only"}, {"net": "4370.00"}),
        ("mandate", {"sickness": False}, {"net": "3911.67"}),
        (
            "mandate",
            {"insurance": "student", "relief_months": 12},
            {"net": "5000.00"},
        ),
        ("specific_work", {}, {"net": "4820.00", "pension": "0.00"}),
    ],
)
def test_mandate_and_specific_work(kind, options, expected):
    result = contract_result(request(kind=kind, amounts=[5000], **options))
    month = result["months"][0]
    for field, value in expected.items():
        assert month[field] == value


def test_ppe_savings_accepts_numeric_percents():
    result = contract_result(
        request(
            savings={
                "plan": "ppe",
                "employee_percent": 0,
                "employer_percent": "3.5",
            }
        )
    )
    month = result["months"][0]
    assert month["net"] == "5749.91"
    assert month["employee_savings"] == "0.00"
    assert month["employer_savings"] == "280.00"


@pytest.mark.parametrize("value", ["8000", "8000,00", 8000, D("8000")])
def test_amount_input_types(value):
    result = contract_result(request(amounts=[value]))
    assert result["months"][0]["net"] == "5783.91"


@pytest.mark.parametrize(
    "data, field",
    [
        ({"amounts": [8000]}, "kind"),
        ({"kind": "employment"}, "amounts"),
        (request(amount=100), "amount"),
        (request(amounts="8000"), "amounts"),
        (request(amounts=[True]), "amounts"),
        (request(amounts=[8000.0]), "amounts"),
        (request(amounts=[None]), "amounts"),
        (request(amounts=[[8000]]), "amounts"),
        (request(year="2027"), "year"),
        (request(year=True), "year"),
        (request(relief_months="12"), "relief_months"),
        (request(relief_months=True), "relief_months"),
        (request(commuting=1), "commuting"),
        (request(from_net=1), "from_net"),
        (request(low_rate_only=1), "low_rate_only"),
        (request(labour_fund=1), "labour_fund"),
        (request(sickness=1), "sickness"),
        (request(kind="other"), "kind"),
        (request(kind=1), "kind"),
        (request(kind="mandate", insurance="other"), "insurance"),
        (
            request(savings={"employee_percent": "2", "employer_percent": "1.5"}),
            "savings.plan",
        ),
        (
            request(
                savings={
                    "plan": "ppk",
                    "employee_percent": "2",
                    "employer_percent": "1.5",
                    "unknown": 1,
                }
            ),
            "savings.unknown",
        ),
        (request(savings=[]), "savings"),
        (
            request(savings={"plan": "ppk", "employer_percent": "1.5"}),
            "savings.employee_percent",
        ),
        (
            request(savings={"plan": "ppk", "employee_percent": "2"}),
            "savings.employer_percent",
        ),
        (
            request(
                savings={
                    "plan": "other",
                    "employee_percent": "2",
                    "employer_percent": "1.5",
                }
            ),
            "savings.plan",
        ),
        (request(kind="specific_work", insurance="full"), "insurance"),
        (request(kind="specific_work", sickness=True), "sickness"),
        (request(kind="specific_work", labour_fund=True), "labour_fund"),
    ],
)
def test_request_errors_name_the_field(data, field):
    with pytest.raises(RequestError, match=rf"^{re.escape(field)}:"):
        contract_result(data)


def test_request_must_be_an_object():
    with pytest.raises(RequestError, match="^request:"):
        contract_result([])


@pytest.mark.parametrize(
    "data",
    [
        request(year=2024),
        request(amounts=["abc"]),
        request(amounts=[8000, 9000]),
        request(amounts=[]),
        request(reduction=200),
        request(relief_months=13),
        request(kind="mandate", commuting=True),
    ],
)
def test_existing_value_errors_are_not_request_errors(data):
    with pytest.raises(ValueError) as error:
        contract_result(data)
    assert error.type is ValueError


@pytest.mark.parametrize("field", ["amounts", "author_percent"])
@pytest.mark.parametrize("number", ["1e5000000", "1e9999999999", "1e-9999999999", "0e9999999999"])
def test_extreme_numbers_are_refused_with_a_short_message(number, field):
    value = D(number)
    with pytest.raises(ValueError) as error:
        contract_result(request(**{field: [value] if field == "amounts" else value}))
    assert error.type is ValueError
    assert len(str(error.value)) < 1000


@pytest.mark.parametrize("number", ["1e20", "1e21"])
def test_amounts_around_the_exponent_limit_are_refused(number):
    with pytest.raises(ValueError) as error:
        contract_result(request(amounts=[D(number)]))
    assert error.type is ValueError


@pytest.mark.parametrize(
    "number, plain",
    [
        ({"amounts": [D("8e3")]}, {"amounts": [8000]}),
        ({"amounts": [D("8000.50")]}, {"amounts": ["8000.50"]}),
        ({"author_percent": D("5e1")}, {"author_percent": "50"}),
    ],
)
def test_ordinary_decimals_equal_plain_numbers(number, plain):
    assert contract_result(request(**number)) == contract_result(request(**plain))
