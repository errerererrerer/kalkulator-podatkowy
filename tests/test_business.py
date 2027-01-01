"""Self-employed."""

from decimal import Decimal as D

import pytest

from taxcalc.business import (
    BusinessTerms,
    SocialPlan,
    TaxForm,
    business_health,
    business_social,
    revenue_for_net,
    yearly_business,
)
from taxcalc.rates import rates_for

RATES = rates_for(2027)


@pytest.mark.parametrize(
    "year, full, preferential, scale, flat",
    [
        (2025, "1773.96", "442.90", "114160.40", "113013.52"),
        (2026, "1926.76", "456.18", "113078.80", "111601.80"),
        (2027, "2052.15", "469.85", "112190.48", "110442.92"),
    ],
)
def test_years(year, full, preferential, scale, flat):
    rates = rates_for(year)
    assert business_social(SocialPlan.FULL, rates).total == D(full)
    assert business_social(SocialPlan.PREFERENTIAL, rates).total == D(preferential)
    for form, net in ((TaxForm.SCALE, scale), (TaxForm.FLAT, flat)):
        assert yearly_business([D(15000)], BusinessTerms(D(1000), form=form), rates).net == D(net)
    assert business_health(D(1000), TaxForm.FLAT, 1, rates) == rates.business.health_min_january
    assert business_health(D(1000), TaxForm.FLAT, 2, rates) == rates.business.health_min


def test_health_deduction_cap_and_variable_revenue():
    year = yearly_business([D(30000)], BusinessTerms(D(2000), form=TaxForm.FLAT), RATES)
    assert (year.health, year.tax, year.net) == (D("15257.28"), 56292, D("239824.92"))
    revenues = [D(10000)] * 6 + [D(20000)] * 6
    year = yearly_business(revenues, BusinessTerms(D(1000), form=TaxForm.FLAT), RATES)
    assert (year.health, year.net) == (D("7642.68"), D("109942.52"))


@pytest.mark.parametrize(
    "plan, form, net",
    [
        (SocialPlan.PREFERENTIAL, TaxForm.SCALE, "1028.76"),
        (SocialPlan.START_RELIEF, TaxForm.FLAT, "5399.96"),
        (SocialPlan.FULL, TaxForm.SCALE, "-17958.84"),
    ],
)
def test_small_business_and_loss(plan, form, net):
    assert yearly_business([D(5000)], BusinessTerms(D(4000), plan, form), RATES).net == D(net)


def test_labour_fund_and_inverse():
    assert business_social(SocialPlan.FULL, RATES, False).total == D("1904.66")
    assert revenue_for_net(D(10000), BusinessTerms(D(1000)), RATES) == D("16103.07")


def test_errors():
    for call in (
        lambda: BusinessTerms(D(-1)),
        lambda: business_health(D(1), TaxForm.FLAT, 13, RATES),
        lambda: yearly_business([D(-1)], BusinessTerms(), RATES),
        lambda: yearly_business([D(100000)], BusinessTerms(), RATES),
        lambda: revenue_for_net(D(0), BusinessTerms(), RATES),
    ):
        with pytest.raises(ValueError):
            call()
