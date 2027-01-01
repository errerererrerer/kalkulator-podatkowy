"""One month of pay. The amounts come from a separate reference script and published examples."""

from decimal import Decimal as D

import pytest

from taxcalc.payroll import TaxBase, YearToDate, monthly_payslip
from taxcalc.rates import rates_for
from taxcalc.terms import Contract, ContractKind, Insurance, SavingsKind, SavingsPlan, Terms

PPK = SavingsPlan(SavingsKind.PPK, D("0.02"), D("0.015"))
PPE = SavingsPlan(SavingsKind.PPE, D(0), D("0.035"))
MANDATE = Contract(ContractKind.MANDATE)
WORK = Contract(ContractKind.SPECIFIC_WORK)


def pay(gross, year=2027, so_far=YearToDate(), contract=Contract(), **options):
    """A payslip with the given options."""
    return monthly_payslip(D(gross), Terms(**options), rates_for(year), so_far, contract)


@pytest.mark.parametrize("year", [2025, 2026, 2027])
def test_salary_of_8000(year):
    slip = pay(8000, year)
    paid = slip.contributions
    assert [paid.pension, paid.disability, paid.sickness] == [D("780.80"), 120, 196]
    assert (paid.health, slip.tax, slip.net) == (D("621.29"), 498, D("5783.91"))
    assert slip.employer_cost == D("9638.40")


@pytest.mark.parametrize(
    "year, gross, net, cost",
    [
        (2025, 4666, "3510.92", "5621.60"),
        (2026, 4806, "3605.85", "5790.28"),  # published example
        (2027, 4950, "3703.93", "5963.77"),
    ],
)
def test_minimum_wage(year, gross, net, cost):
    slip = pay(gross, year)
    assert (slip.net, slip.employer_cost) == (D(net), D(cost))


@pytest.mark.parametrize(
    "gross, health, net", [(500, "0", "431.45"), (1000, "60.45", "802.45")]  # published examples
)
def test_health_is_cut_for_low_pay(gross, health, net):
    slip = pay(gross)
    assert (slip.contributions.health, slip.net) == (D(health), D(net))


@pytest.mark.parametrize(
    "options, net",
    [
        ({"commuting": True}, "5789.91"),
        ({"reduction": D(150)}, "5633.91"),
        ({"reduction": D(0)}, "5483.91"),
        ({"author_share": D("0.5")}, "5990.91"),
        ({"author_share": D("0.8")}, "6118.32"),
        ({"author_share": D(1)}, "6246.12"),
        ({"relief_months": 12}, "6281.91"),
        ({"savings": PPK}, "5608.91"),
        ({"savings": PPE}, "5749.91"),
        ({"savings": PPK, "relief_months": 12}, "6121.91"),
    ],
)
def test_options_of_8000(options, net):
    assert pay(8000, **options).net == D(net)


def test_author_costs_are_half_or_quarter_of_the_base():
    assert pay(8000, author_share=D(1)).base.author_costs == D("3451.60")
    assert pay(8000, author_share=D("0.5")).base.author_costs == D("1725.80")


def test_employer_cost():
    assert pay(8000, labour_fund=False).employer_cost == D("9434.40")
    assert pay(4000).employer_cost == D("4721.20")  # below the minimum wage: no labour fund
    assert pay(8000, savings=PPK).employer_cost == D("9758.40")


def test_pension_cap():
    slip = pay(40000, so_far=YearToDate(7, D(280000)))
    assert slip.contributions.pension == D("2048.62")
    assert slip.contributions.disability == D("314.85")
    assert slip.employer_cost == D("45100.97")
    assert pay(40000, so_far=YearToDate(8, D(320000))).contributions.pension == 0


def test_tax_over_the_threshold():
    so_far = YearToDate(9, D(135000), TaxBase(income=D("114241.50"), old_income=D("114241.50")))
    assert pay(15000, so_far=so_far).tax == 2610


@pytest.mark.parametrize(
    "contract, options, net",
    [
        (MANDATE, {}, "3812.19"),
        (Contract(ContractKind.MANDATE, sickness=False), {}, "3911.67"),
        (MANDATE, {"relief_months": 12}, "3926.19"),
        (MANDATE, {"author_share": D(1)}, "3947.81"),
        (MANDATE, {"savings": PPK}, "3703.19"),
        (Contract(ContractKind.MANDATE, Insurance.HEALTH_ONLY), {}, "4370"),
        (Contract(ContractKind.MANDATE, Insurance.STUDENT), {}, "4820"),
        (Contract(ContractKind.MANDATE, Insurance.STUDENT), {"relief_months": 12}, "5000"),
        (WORK, {}, "4820"),
        (WORK, {"author_share": D(1)}, "5000"),
        (WORK, {"reduction": D(0)}, "4520"),
    ],
)
def test_civil_contracts_of_5000(contract, options, net):
    assert pay(5000, contract=contract, **options).net == D(net)


def test_published_mandate_with_author_costs():
    slip = pay(6000, 2026, contract=MANDATE, author_share=D(1), reduction=D(0))
    assert (slip.contributions.health, slip.tax, slip.net) == (D("440.13"), 311, D("4426.27"))


@pytest.mark.parametrize(
    "options",
    [
        {"reduction": D(200)},
        {"author_share": D("-0.1")},
        {"author_share": D("1.1")},
        {"relief_months": 13},
    ],
)
def test_bad_terms(options):
    with pytest.raises(ValueError):
        Terms(**options)


@pytest.mark.parametrize(
    "contract, options",
    [
        (WORK, {"relief_months": 1}),
        (WORK, {"commuting": True}),
        (WORK, {"savings": PPK}),
        (MANDATE, {"low_rate_only": True}),
        (Contract(ContractKind.MANDATE, Insurance.STUDENT), {"savings": PPK}),
    ],
)
def test_options_that_do_not_fit_the_contract(contract, options):
    with pytest.raises(ValueError):
        pay(5000, contract=contract, **options)


def test_bad_contract_and_gross():
    with pytest.raises(ValueError):
        Contract(insurance=Insurance.STUDENT)
    with pytest.raises(ValueError):
        pay(0)


@pytest.mark.parametrize(
    "kind, employee, employer, good",
    [
        ("PPK", "0.005", "0.015", True),
        ("PPK", "0.04", "0.04", True),
        ("PPK", "0.004", "0.015", False),
        ("PPK", "0.041", "0.015", False),
        ("PPK", "0.02", "0.014", False),
        ("PPK", "0.02", "0.041", False),
        ("PPE", "0", "0.07", True),
        ("PPE", "0", "0.071", False),
        ("PPE", "0", "0", False),
    ],
)
def test_savings_limits(kind, employee, employer, good):
    if good:
        assert SavingsPlan(SavingsKind(kind), D(employee), D(employer))
    else:
        with pytest.raises(ValueError, match="musi być w zakresie"):
            SavingsPlan(SavingsKind(kind), D(employee), D(employer))
