"""Contributions of the employee and the full cost of the employer."""

from dataclasses import dataclass
from decimal import Decimal

from taxcalc.money import ZERO, to_grosz
from taxcalc.rates import Rates
from taxcalc.terms import Contract


@dataclass(frozen=True)
class Contributions:
    """Contributions taken from the gross pay."""

    pension: Decimal = ZERO
    disability: Decimal = ZERO
    sickness: Decimal = ZERO
    health: Decimal = ZERO

    @property
    def social(self) -> Decimal:
        """Pension, disability and sickness together."""
        return self.pension + self.disability + self.sickness


def _capped(gross: Decimal, gross_so_far: Decimal, rates: Rates) -> Decimal:
    """The part of the pay that still fits in the yearly pension base."""
    return max(ZERO, min(gross, rates.limits.pension_base_cap - gross_so_far))


def social_contributions(
    gross: Decimal, gross_so_far: Decimal, rates: Rates, contract: Contract
) -> Contributions:
    """Social contributions of one month; the health contribution is added later."""
    if not contract.social:
        return Contributions()
    base = _capped(gross, gross_so_far, rates)
    return Contributions(
        pension=to_grosz(base * rates.employee.pension),
        disability=to_grosz(base * rates.employee.disability),
        sickness=to_grosz(gross * rates.employee.sickness) if contract.sickness else ZERO,
    )


def employer_contributions(
    gross: Decimal, gross_so_far: Decimal, rates: Rates, labour_fund: bool = True
) -> Decimal:
    """Everything the employer pays on top of a salary with full contributions."""
    base, employer = _capped(gross, gross_so_far, rates), rates.employer
    parts = [base * employer.pension, base * employer.disability, gross * employer.accident]
    if labour_fund:
        parts.append(gross * employer.guaranteed_benefits)
        if gross >= rates.limits.minimum_wage:
            parts.append(gross * employer.labour_fund)
    return sum(map(to_grosz, parts), ZERO)
