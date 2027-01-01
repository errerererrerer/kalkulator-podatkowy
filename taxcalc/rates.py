"""Rates and thresholds of a tax year, read from ``data/<year>.toml``.

A new year is a new file; no code changes.
"""

import tomllib
from dataclasses import dataclass, fields
from decimal import Decimal
from functools import lru_cache
from importlib import resources
from importlib.resources.abc import Traversable


@dataclass(frozen=True)
class EmployeeRates:
    """Contributions paid from the gross salary."""

    pension: Decimal
    disability: Decimal
    sickness: Decimal
    health: Decimal


@dataclass(frozen=True)
class EmployerRates:
    """Contributions paid by the employer on top of the gross salary."""

    pension: Decimal
    disability: Decimal
    accident: Decimal
    labour_fund: Decimal
    guaranteed_benefits: Decimal


@dataclass(frozen=True)
class TaxScale:
    """The two-step tax scale."""

    threshold: Decimal
    low_rate: Decimal
    high_rate: Decimal
    yearly_reduction: Decimal
    income_max: Decimal

    def tax(self, low_part: Decimal, high_part: Decimal) -> Decimal:
        """Tax before the reduction."""
        return low_part * self.low_rate + high_part * self.high_rate

    def yearly_tax(self, base: Decimal) -> Decimal:
        """Tax of a whole year before rounding, never negative."""
        low = min(base, self.threshold)
        return max(Decimal(0), self.tax(low, base - low) - self.yearly_reduction)


@dataclass(frozen=True)
class CostRules:
    """Deductible costs."""

    standard: Decimal
    commuting: Decimal
    author_rate: Decimal
    author_cap: Decimal
    contract_rate: Decimal


@dataclass(frozen=True)
class Limits:
    """Yearly and monthly limits."""

    minimum_wage: Decimal
    pension_base_cap: Decimal
    youth_relief: Decimal


@dataclass(frozen=True)
class HealthFloor:
    """Tax rules of 31.12.2021: the health contribution is cut to the advance they give."""

    low_rate: Decimal
    high_rate: Decimal
    threshold: Decimal
    reduction: Decimal


@dataclass(frozen=True)
class BusinessRates:
    """Contribution bases and flat tax of the self-employed."""

    full_base: Decimal
    preferential_base: Decimal
    health_min_january: Decimal
    health_min: Decimal
    flat_health: Decimal
    flat_tax: Decimal
    flat_health_cap: Decimal


@dataclass(frozen=True)
class Rates:  # pylint: disable=too-many-instance-attributes
    """Everything that depends on the tax year."""

    year: int
    employee: EmployeeRates
    employer: EmployerRates
    tax: TaxScale
    costs: CostRules
    limits: Limits
    health_floor: HealthFloor
    business: BusinessRates


def _data_dir() -> Traversable:
    return resources.files("taxcalc") / "data"


def available_years(folder: Traversable | None = None) -> list[int]:
    """Years that have a data file, oldest first."""
    names = [item.name for item in (folder or _data_dir()).iterdir()]
    return sorted(int(n[:-5]) for n in names if n.endswith(".toml") and n[:-5].isdigit())


def load_rates(year: int, folder: Traversable | None = None) -> Rates:
    """Read and check the file of a year."""
    folder = folder or _data_dir()
    years = available_years(folder)
    if year not in years:
        raise ValueError(f"Brak stawek na rok {year}. Dostępne lata: {', '.join(map(str, years))}.")
    text = (folder / f"{year}.toml").read_text(encoding="utf-8")
    data = tomllib.loads(text, parse_float=Decimal)
    parts = {}
    for part in fields(Rates)[1:]:
        section = data.get(part.name, {})
        for field in fields(part.type):
            if field.name not in section:
                raise ValueError(f"W pliku {year}.toml brakuje pola {part.name}.{field.name}.")
        parts[part.name] = part.type(
            **{field.name: Decimal(section[field.name]) for field in fields(part.type)}
        )
    return Rates(year=year, **parts)


@lru_cache
def rates_for(year: int) -> Rates:
    """Rates of a year from the files of the package."""
    return load_rates(year)
