"""Self-employed: contributions, tax scale and flat tax."""

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from taxcalc.inverse import smallest_amount
from taxcalc.money import ZERO, to_grosz, to_zloty
from taxcalc.payroll import twelve
from taxcalc.rates import Rates


class SocialPlan(Enum):
    """Level of social contributions."""

    FULL = "pelny"
    PREFERENTIAL = "preferencyjny"
    START_RELIEF = "ulga-na-start"


class TaxForm(Enum):
    """Form of taxation."""

    SCALE = "skala"
    FLAT = "liniowy"


@dataclass(frozen=True)
class BusinessSocial:
    """Monthly social contributions, the voluntary sickness one included."""

    pension: Decimal = ZERO
    disability: Decimal = ZERO
    sickness: Decimal = ZERO
    accident: Decimal = ZERO
    labour_fund: Decimal = ZERO

    @property
    def total(self) -> Decimal:
        """All contributions of the month."""
        return self.pension + self.disability + self.sickness + self.accident + self.labour_fund


@dataclass(frozen=True)
class BusinessTerms:
    """Choices of the self-employed; costs are monthly, without VAT."""

    costs: Decimal = ZERO
    plan: SocialPlan = SocialPlan.FULL
    form: TaxForm = TaxForm.SCALE
    labour_fund: bool = True

    def __post_init__(self):
        if self.costs < 0:
            raise ValueError("Koszty nie mogą być ujemne.")


@dataclass(frozen=True)
class BusinessYear:
    """Yearly sums."""

    revenue: Decimal
    costs: Decimal
    social: Decimal
    health: Decimal
    tax: Decimal

    @property
    def net(self) -> Decimal:
        """What is left."""
        return self.revenue - self.costs - self.social - self.health - self.tax


def business_social(plan: SocialPlan, rates: Rates, labour_fund: bool = True) -> BusinessSocial:
    """Social contributions of one month."""
    if plan is SocialPlan.START_RELIEF:
        return BusinessSocial()
    full, employee, employer = plan is SocialPlan.FULL, rates.employee, rates.employer
    base = rates.business.full_base if full else rates.business.preferential_base
    return BusinessSocial(
        pension=to_grosz(base * (employee.pension + employer.pension)),
        disability=to_grosz(base * (employee.disability + employer.disability)),
        sickness=to_grosz(base * employee.sickness),
        accident=to_grosz(base * employer.accident),
        labour_fund=to_grosz(base * employer.labour_fund) if full and labour_fund else ZERO,
    )


def business_health(income: Decimal, form: TaxForm, month: int, rates: Rates) -> Decimal:
    """Health contribution of a month (1-12), never below the minimum."""
    if not 1 <= month <= 12:
        raise ValueError("Miesiąc musi być od 1 do 12.")
    rules = rates.business
    rate = rates.employee.health if form is TaxForm.SCALE else rules.flat_health
    minimum = rules.health_min_january if month == 1 else rules.health_min
    return max(to_grosz(income * rate), minimum)


def _business_year(revenues: list[Decimal], terms: BusinessTerms, rates: Rates) -> BusinessYear:
    social = business_social(terms.plan, rates, terms.labour_fund).total
    incomes = [revenue - terms.costs - social for revenue in revenues]
    health = sum(
        (business_health(x, terms.form, month, rates) for month, x in enumerate(incomes, 1)), ZERO
    )
    income = sum(incomes, ZERO)
    if terms.form is TaxForm.SCALE:
        tax = to_zloty(rates.tax.yearly_tax(to_zloty(max(ZERO, income))))
    else:
        deducted = min(health, rates.business.flat_health_cap)
        tax = to_zloty(to_zloty(max(ZERO, income - deducted)) * rates.business.flat_tax)
    return BusinessYear(sum(revenues, ZERO), terms.costs * 12, social * 12, health, tax)


def yearly_business(revenues: list[Decimal], terms: BusinessTerms, rates: Rates) -> BusinessYear:
    """A year of business from 1 or 12 monthly revenues without VAT."""
    revenues = twelve(revenues)
    if min(revenues) < 0:
        raise ValueError("Przychód nie może być ujemny.")
    year = _business_year(revenues, terms, rates)
    if year.revenue - year.costs - year.social > rates.tax.income_max:
        raise ValueError(
            "Dochód ponad 1 000 000 zł rocznie nie jest obsługiwany (danina solidarnościowa)."
        )
    return year


def revenue_for_net(net: Decimal, terms: BusinessTerms, rates: Rates) -> Decimal:
    """The constant monthly revenue that leaves ``net`` a month on average."""
    if net <= 0:
        raise ValueError("Kwota na rękę musi być większa od zera.")
    return smallest_amount(
        net, lambda revenue: _business_year([revenue] * 12, terms, rates).net / 12
    )
