"""VAT in both directions."""

from dataclasses import dataclass
from decimal import Decimal

from taxcalc.money import to_grosz

VAT_RATES = (23, 8, 5, 0)


@dataclass(frozen=True)
class VatAmount:
    """An amount without tax, the tax and the amount with tax."""

    net: Decimal
    vat: Decimal
    gross: Decimal


def _check(amount: Decimal, rate: int) -> None:
    if rate not in VAT_RATES:
        raise ValueError(f"Stawka VAT to {', '.join(map(str, VAT_RATES))}%, a nie {rate}%.")
    if amount < 0:
        raise ValueError("Kwota nie może być ujemna.")


def add_vat(net: Decimal, rate: int) -> VatAmount:
    """From net to gross."""
    _check(net, rate)
    vat = to_grosz(net * rate / 100)
    return VatAmount(net, vat, net + vat)


def remove_vat(gross: Decimal, rate: int) -> VatAmount:
    """From gross to net."""
    _check(gross, rate)
    vat = to_grosz(gross * rate / (100 + rate))
    return VatAmount(gross - vat, vat, gross)
