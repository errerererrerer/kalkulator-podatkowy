"""Year files: values, missing fields, adding a year."""

from decimal import Decimal
from importlib import resources

import pytest

from taxcalc.rates import available_years, load_rates, rates_for

YEARS = {
    2025: "4666 260190 5203.80 1399.80 381.78 314.96 12900",
    2026: "4806 282600 5652 1441.80 314.96 432.54 14100",
    2027: "4950 300990 6019.80 1485 432.54 445.50 15100",
}


@pytest.mark.parametrize("year", YEARS)
def test_values_that_change_every_year(year):
    rates = rates_for(year)
    business = rates.business
    found = [
        rates.limits.minimum_wage,
        rates.limits.pension_base_cap,
        business.full_base,
        business.preferential_base,
        business.health_min_january,
        business.health_min,
        business.flat_health_cap,
    ]
    assert found == [Decimal(text) for text in YEARS[year].split()]
    assert rates.tax.threshold == 120000 and rates.limits.youth_relief == 85528


def test_known_and_unknown_years():
    assert available_years() == [2025, 2026, 2027]
    with pytest.raises(ValueError, match="2024"):
        load_rates(2024)


def test_new_year_is_only_a_new_file(tmp_path):
    source = resources.files("taxcalc") / "data" / "2027.toml"
    text = source.read_text(encoding="utf-8")
    (tmp_path / "2028.toml").write_text(text.replace("= 4950", "= 5100"), encoding="utf-8")
    assert available_years(tmp_path) == [2028]
    assert load_rates(2028, tmp_path).limits.minimum_wage == 5100


def test_missing_field_is_named(tmp_path):
    source = resources.files("taxcalc") / "data" / "2027.toml"
    text = source.read_text(encoding="utf-8").replace("minimum_wage", "other")
    (tmp_path / "2028.toml").write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match="limits.minimum_wage"):
        load_rates(2028, tmp_path)
