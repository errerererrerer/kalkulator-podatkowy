"""Whole years, the way back from net and the yearly settlement."""

from decimal import Decimal as D

import pytest

from taxcalc.inverse import gross_for_net, yearly_gross_for_net
from taxcalc.payroll import monthly_payslip, year_total, yearly_payslips
from taxcalc.rates import rates_for
from taxcalc.settlement import yearly_settlement
from taxcalc.terms import Contract, ContractKind, SavingsKind, SavingsPlan, Terms

RATES = rates_for(2027)
CONTRACTS = {kind.name: Contract(kind) for kind in ContractKind}
PPK = SavingsPlan(SavingsKind.PPK, D("0.02"), D("0.015"))


def year(*amounts, rates=RATES, kind="EMPLOYMENT", **options):
    """Twelve payslips."""
    return yearly_payslips([D(a) for a in amounts], Terms(**options), rates, CONTRACTS[kind])


@pytest.mark.parametrize(
    "gross, options, net, difference",
    [
        (8000, {}, "69406.92", 5),
        (15000, {}, "120201.96", 2),
        (15000, {"low_rate_only": True}, "126666.96", 6467),
        (8000, {"relief_months": 12}, "74884.92", -498),
        (8000, {"relief_months": 6}, "72394.92", -1798),
        (15000, {"kind": "MANDATE"}, "130026.96", 847),
        (20000, {"kind": "SPECIFIC_WORK"}, "220560", 14400),
    ],
)
def test_year_and_settlement(gross, options, net, difference):
    slips = year(gross, **options)
    assert year_total(slips).net == D(net)
    assert yearly_settlement(slips, RATES).difference == difference


def test_second_tax_step():
    nets = [slip.net for slip in year(15000)]
    assert nets == [D("10555.58")] * 9 + [D("9168.58")] + [D("8016.58")] * 2


def test_pension_cap_in_a_year():
    slips = year(40000)
    assert [slips[7].net, slips[8].net] == [D("22007.44"), D("23402.20")]
    total = year_total(slips)
    assert (total.net, total.employer_cost) == (D("284827.16"), D("549196.97"))
    assert year_total(year(25000, rates=rates_for(2025))).net == D("183936.82")


def test_variable_pay_and_empty_months():
    slips = year(*[8000] * 11, 30000)
    assert (slips[11].tax, slips[11].net) == (2776, D("20781.17"))
    slips = year(0, *[8000] * 11)
    assert slips[0].net == 0 and year_total(slips).gross == 88000


def test_author_costs_cap():
    slips = year(25000, author_share=D(1))
    assert slips[11].base.author_costs == D("1351.25")
    total = year_total(slips)
    assert (total.base.author_costs, total.net) == (120000, D("219951.00"))


def test_youth_relief_runs_out():
    slips = year(8000, relief_months=12)
    assert (slips[10].base.exempt, slips[10].base.income) == (5528, D("1883.09"))
    slips = year(15000, relief_months=12, author_share=D("0.8"))
    assert slips[5].base.author_costs == D("1543.56")
    assert year_total(slips).net == D("137730.96")
    assert year_total(year(8000, relief_months=12, savings=PPK)).net == D("72885.92")


@pytest.mark.parametrize("amounts", [[], [1, 2], [0], [100000]])
def test_bad_years(amounts):
    with pytest.raises(ValueError):
        year(*amounts)
    with pytest.raises(ValueError):
        year_total([])


def test_gross_for_net():
    assert gross_for_net(D(6000), Terms(), RATES) == D("8317.21")
    grosses = yearly_gross_for_net([D(10000)], Terms(), RATES)
    assert grosses == [D("14185.48")] * 10 + [D("18859.23"), D("18896.15")]
    grosses = yearly_gross_for_net([D(0)] + [D(6000)] * 11, Terms(), RATES)
    assert grosses[:2] == [0, D("8317.21")]
    with pytest.raises(ValueError):
        gross_for_net(D(0), Terms(), RATES)


@pytest.mark.parametrize("net", [3000, 5000, 20000])
@pytest.mark.parametrize("kind, relief", [("EMPLOYMENT", 0), ("EMPLOYMENT", 12), ("MANDATE", 12)])
def test_one_grosz_less_is_not_enough(net, kind, relief):
    terms, contract = Terms(relief_months=relief), CONTRACTS[kind]
    gross = gross_for_net(D(net), terms, RATES, contract=contract)
    assert monthly_payslip(gross, terms, RATES, contract=contract).net >= net
    assert monthly_payslip(gross - D("0.01"), terms, RATES, contract=contract).net < net
