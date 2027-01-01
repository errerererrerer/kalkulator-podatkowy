"""From the amount in hand back to the gross amount."""

from collections.abc import Callable
from decimal import Decimal

from taxcalc.money import ZERO
from taxcalc.payroll import EMPLOYMENT, YearToDate, monthly_payslip, twelve
from taxcalc.rates import Rates
from taxcalc.terms import Contract, Terms


def smallest_amount(target: Decimal, result: Callable[[Decimal], Decimal]) -> Decimal:
    """Bisect whole grosze for an amount whose result reaches the target.

    The result of the amount lower by one grosz is below the target. Because tax is rounded
    to whole zloty, several amounts may have this property; one of them is returned.
    """
    low, high = 0, max(1, int(target * 100))
    while result(Decimal(high) / 100) < target:
        low, high = high, high * 2
    while high - low > 1:
        middle = (low + high) // 2
        if result(Decimal(middle) / 100) >= target:
            high = middle
        else:
            low = middle
    return Decimal(high) / 100


def gross_for_net(
    net: Decimal,
    terms: Terms,
    rates: Rates,
    so_far: YearToDate = YearToDate(),
    contract: Contract = EMPLOYMENT,
) -> Decimal:
    """The gross pay of one month that leaves ``net`` in hand."""
    if net <= 0:
        raise ValueError("Kwota na rękę musi być większa od zera.")
    return smallest_amount(
        net, lambda gross: monthly_payslip(gross, terms, rates, so_far, contract).net
    )


def yearly_gross_for_net(
    amounts: list[Decimal], terms: Terms, rates: Rates, contract: Contract = EMPLOYMENT
) -> list[Decimal]:
    """Gross pay of twelve months for the given amounts in hand."""
    so_far, result = YearToDate(), []
    for net in twelve(amounts):
        gross = gross_for_net(net, terms, rates, so_far, contract) if net else ZERO
        result.append(gross)
        if gross:
            so_far = so_far.add(monthly_payslip(gross, terms, rates, so_far, contract))
        else:
            so_far = YearToDate(so_far.months + 1, so_far.gross, so_far.base)
    return result
