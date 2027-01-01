"""Rounding, reading and printing of amounts."""

import re
from decimal import ROUND_HALF_UP, Decimal

ZERO = Decimal(0)
AMOUNT_MAX = Decimal(10_000_000)


def to_grosz(value: Decimal) -> Decimal:
    """Round to 0.01, halves up."""
    return value.quantize(Decimal("0.01"), ROUND_HALF_UP)


def to_zloty(value: Decimal) -> Decimal:
    """Round to whole zloty, halves up."""
    return value.quantize(Decimal(1), ROUND_HALF_UP)


def parse_amount(text: str) -> Decimal:
    """Read an amount such as ``8000``, ``8000.50`` or ``8000,50``."""
    if not re.fullmatch(r"[0-9]+([.,][0-9]{1,2})?", text):
        raise ValueError(f"„{text}” to nie jest poprawna kwota. Przykład: 8000 albo 8000,50.")
    value = Decimal(text.replace(",", "."))
    if value > AMOUNT_MAX:
        raise ValueError(f"Kwota {text} jest za duża.")
    return value


def parse_percent(text: str) -> Decimal:
    """Read a percentage such as ``2`` or ``1,5`` and return the fraction."""
    if not re.fullmatch(r"[0-9]+([.,][0-9]+)?", text) or Decimal(text.replace(",", ".")) > 100:
        raise ValueError(f"„{text}” to nie jest poprawny procent. Podaj liczbę od 0 do 100.")
    return Decimal(text.replace(",", ".")) / 100


def format_amount(value: Decimal) -> str:
    """Print an amount the Polish way, for example ``5783,91 zł``."""
    return f"{to_grosz(value):.2f} zł".replace(".", ",")
