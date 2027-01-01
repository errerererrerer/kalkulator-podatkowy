"""What the user can choose: the contract, the tax options and the savings plan."""

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from taxcalc.money import ZERO


class ContractKind(Enum):
    """Kind of contract."""

    EMPLOYMENT = "etat"
    MANDATE = "zlecenie"
    SPECIFIC_WORK = "dzieło"


class Insurance(Enum):
    """Which contributions a mandate contract has."""

    FULL = "pelne"
    HEALTH_ONLY = "zdrowotne"
    STUDENT = "student"


@dataclass(frozen=True)
class Contract:
    """A contract with its insurance; sickness insurance is voluntary for a mandate."""

    kind: ContractKind = ContractKind.EMPLOYMENT
    insurance: Insurance = Insurance.FULL
    sickness: bool = True

    def __post_init__(self):
        standard = self.insurance is Insurance.FULL and self.sickness
        if self.kind is ContractKind.EMPLOYMENT and not standard:
            raise ValueError("Etat ma zawsze pełne ubezpieczenie z chorobowym.")

    @property
    def social(self) -> bool:
        """True when pension and disability contributions are due."""
        return self.kind is not ContractKind.SPECIFIC_WORK and self.insurance is Insurance.FULL

    @property
    def health(self) -> bool:
        """True when the health contribution is due."""
        return self.kind is not ContractKind.SPECIFIC_WORK and (
            self.insurance is not Insurance.STUDENT
        )


class SavingsKind(Enum):
    """Kind of savings plan."""

    PPK = "PPK"
    PPE = "PPE"


# the allowed fractions: employee from-to, employer from-to
SAVINGS_LIMITS = {
    SavingsKind.PPK: (Decimal("0.005"), Decimal("0.04"), Decimal("0.015"), Decimal("0.04")),
    SavingsKind.PPE: (ZERO, Decimal(1), Decimal("0.001"), Decimal("0.07")),
}


@dataclass(frozen=True)
class SavingsPlan:
    """PPK or PPE with the rates of both sides."""

    kind: SavingsKind
    employee_rate: Decimal
    employer_rate: Decimal

    def __post_init__(self):
        low, high, employer_low, employer_high = SAVINGS_LIMITS[self.kind]
        for who, rate, start, end in (
            ("pracownika", self.employee_rate, low, high),
            ("pracodawcy", self.employer_rate, employer_low, employer_high),
        ):
            if not start <= rate <= end:
                span = f"{float(start * 100):g}–{float(end * 100):g}%".replace(".", ",")
                raise ValueError(f"Wpłata {who} do {self.kind.value} musi być w zakresie {span}.")


@dataclass(frozen=True)
class Terms:
    """Tax options of the person."""

    commuting: bool = False  # higher costs for work outside the place of residence
    reduction: Decimal = Decimal(300)  # monthly tax reduction from PIT-2
    low_rate_only: bool = False  # PIT-2 statement: no 32% advances
    author_share: Decimal = ZERO  # part of the pay with 50% costs, 0-1
    relief_months: int = 0  # months of the youth relief, counted from January
    savings: SavingsPlan | None = None
    labour_fund: bool = True

    def __post_init__(self):
        if self.reduction not in (300, 150, 100, 0):
            raise ValueError("Kwota zmniejszająca podatek to 300, 150, 100 albo 0 zł miesięcznie.")
        if not 0 <= self.author_share <= 1:
            raise ValueError("Udział 50% kosztów musi być od 0 do 100%.")
        if not 0 <= self.relief_months <= 12:
            raise ValueError("Liczba miesięcy ulgi dla młodych musi być od 0 do 12.")

    def check(self, contract: Contract) -> None:
        """Refuse options that the contract does not allow."""
        kind = contract.kind
        if kind is not ContractKind.EMPLOYMENT and self.commuting:
            raise ValueError("Podwyższone koszty za dojazd są tylko przy etacie.")
        if kind is not ContractKind.EMPLOYMENT and self.low_rate_only:
            raise ValueError("Oświadczenie o niepobieraniu 32% dotyczy tylko etatu.")
        if kind is ContractKind.SPECIFIC_WORK and self.relief_months:
            raise ValueError("Ulga dla młodych nie obejmuje umowy o dzieło.")
        if self.savings and not contract.social:
            raise ValueError("PPK i PPE wymagają umowy z pełnymi składkami społecznymi.")
