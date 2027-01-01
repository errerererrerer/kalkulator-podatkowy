"""Yearly settlement: what is left to pay or comes back."""

from dataclasses import dataclass
from decimal import Decimal

from taxcalc.money import to_zloty
from taxcalc.payroll import Payslip, year_total
from taxcalc.rates import Rates


@dataclass(frozen=True)
class Settlement:
    """Tax of the year against the advances; a positive difference is to be paid."""

    income: Decimal
    tax_due: Decimal
    advances: Decimal

    @property
    def difference(self) -> Decimal:
        """Tax due minus advances."""
        return self.tax_due - self.advances


def yearly_settlement(payslips: list[Payslip], rates: Rates) -> Settlement:
    """Settle the year individually, without a spouse or other reliefs."""
    total = year_total(payslips)
    income = to_zloty(total.base.income)
    return Settlement(income, to_zloty(rates.tax.yearly_tax(income)), total.tax)
