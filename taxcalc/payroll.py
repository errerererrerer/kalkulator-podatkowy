"""Take-home pay from employment, mandate and specific-work contracts, month by month."""

from dataclasses import dataclass, fields, replace
from decimal import Decimal

from taxcalc.money import ZERO, to_grosz, to_zloty
from taxcalc.rates import Rates
from taxcalc.social import Contributions, employer_contributions, social_contributions
from taxcalc.terms import Contract, ContractKind, Terms

EMPLOYMENT = Contract()


@dataclass(frozen=True)
class Savings:
    """Payments to PPK or PPE."""

    employee: Decimal = ZERO
    employer: Decimal = ZERO


@dataclass(frozen=True)
class TaxBase:
    """How the taxable income was built."""

    income: Decimal = ZERO
    old_income: Decimal = ZERO  # income without the youth relief, for the health contribution
    exempt: Decimal = ZERO
    author_costs: Decimal = ZERO
    other_costs: Decimal = ZERO


@dataclass(frozen=True)
class Payslip:
    """The result of one month, or the sum of a year."""

    gross: Decimal = ZERO
    contributions: Contributions = Contributions()
    tax: Decimal = ZERO
    net: Decimal = ZERO
    employer_cost: Decimal = ZERO
    base: TaxBase = TaxBase()
    savings: Savings = Savings()


@dataclass(frozen=True)
class YearToDate:
    """Sums of the earlier months of the year."""

    months: int = 0
    gross: Decimal = ZERO
    base: TaxBase = TaxBase()

    def add(self, payslip: Payslip) -> "YearToDate":
        """The sums after one more month."""
        return YearToDate(
            self.months + 1, self.gross + payslip.gross, _add(self.base, payslip.base)
        )


@dataclass(frozen=True)
class _Pay:
    """One month of pay before tax."""

    gross: Decimal
    social: Decimal
    employer_savings: Decimal

    @property
    def revenue(self) -> Decimal:
        """Taxable revenue: the employer's savings payment counts too."""
        return self.gross + self.employer_savings

    @property
    def cost_base(self) -> Decimal:
        """What percentage costs are counted from."""
        return self.gross - self.social


def _add(one, two):
    """Add two dataclasses of amounts field by field, nested ones included."""
    pairs = {f.name: (getattr(one, f.name), getattr(two, f.name)) for f in fields(one)}
    return type(one)(
        **{name: a + b if isinstance(a, Decimal) else _add(a, b) for name, (a, b) in pairs.items()}
    )


def _costs(pay: _Pay, taxed: Decimal, terms: Terms, contract: Contract, rates: Rates):
    """Author's costs (before the yearly cap) and the other costs of the taxed part (0-1)."""
    rules, base = rates.costs, pay.cost_base * taxed
    author = to_grosz(base * terms.author_share * rules.author_rate)
    if contract.kind is not ContractKind.EMPLOYMENT:
        return author, to_grosz(base * (1 - terms.author_share) * rules.contract_rate)
    if not taxed or terms.author_share == 1:
        return author, ZERO
    return author, rules.commuting if terms.commuting else rules.standard


def _tax_base(
    pay: _Pay, terms: Terms, rates: Rates, so_far: YearToDate, contract: Contract
) -> TaxBase:
    """Split the revenue into the exempt part, costs and income."""
    exempt = ZERO
    if so_far.months < terms.relief_months:
        exempt = min(pay.revenue, rates.limits.youth_relief - so_far.base.exempt)
    taxed = (pay.revenue - exempt) / pay.revenue
    author, other = _costs(pay, taxed, terms, contract, rates)
    cap_left = rates.costs.author_cap - so_far.base.exempt - exempt - so_far.base.author_costs
    author = min(author, max(ZERO, cap_left))
    income = pay.revenue - exempt - to_grosz(pay.social * taxed) - author - other
    old_income = pay.revenue - pay.social - sum(_costs(pay, Decimal(1), terms, contract, rates))
    return TaxBase(max(ZERO, income), max(ZERO, old_income), exempt, author, other)


def _advance(
    income: Decimal, income_so_far: Decimal, terms: Terms, rates: Rates, contract: Contract
) -> Decimal:
    """The monthly tax advance."""
    base, scale = to_zloty(income), rates.tax
    low = base
    if contract.kind is ContractKind.EMPLOYMENT and not terms.low_rate_only:
        low = max(ZERO, min(base, scale.threshold - income_so_far))
    return max(ZERO, to_zloty(scale.tax(low, base - low) - terms.reduction))


def _health(
    pay: _Pay, old_incomes: tuple[Decimal, Decimal], terms: Terms, rates: Rates, contract: Contract
) -> Decimal:
    """9% of the pay, but not more than the advance under the tax rules of 2021."""
    if not contract.health:
        return ZERO
    floor, (income, income_so_far) = rates.health_floor, old_incomes
    rate = floor.high_rate if income_so_far > floor.threshold else floor.low_rate
    reduced = contract.kind is ContractKind.EMPLOYMENT and terms.reduction > 0
    old_advance = to_zloty(income) * rate - (floor.reduction if reduced else ZERO)
    full = to_grosz(pay.cost_base * rates.employee.health)
    return min(full, max(ZERO, to_grosz(old_advance)))


def monthly_payslip(
    gross: Decimal,
    terms: Terms,
    rates: Rates,
    so_far: YearToDate = YearToDate(),
    contract: Contract = EMPLOYMENT,
) -> Payslip:
    """Everything that happens to the gross pay of one month."""
    terms.check(contract)
    if gross <= 0:
        raise ValueError("Kwota brutto musi być większa od zera.")
    social = social_contributions(gross, so_far.gross, rates, contract)
    savings = Savings()
    if terms.savings:
        savings = Savings(
            to_grosz(gross * terms.savings.employee_rate),
            to_grosz(gross * terms.savings.employer_rate),
        )
    pay = _Pay(gross, social.social, savings.employer)
    base = _tax_base(pay, terms, rates, so_far, contract)
    tax = _advance(base.income, so_far.base.income, terms, rates, contract)
    health = _health(pay, (base.old_income, so_far.base.old_income), terms, rates, contract)
    cost = gross + savings.employer
    if contract.social:
        cost += employer_contributions(gross, so_far.gross, rates, terms.labour_fund)
    return Payslip(
        gross=gross,
        contributions=replace(social, health=health),
        tax=tax,
        net=gross - social.social - health - tax - savings.employee,
        employer_cost=cost,
        base=base,
        savings=savings,
    )


def twelve(amounts: list[Decimal]) -> list[Decimal]:
    """One amount means the same amount every month."""
    if len(amounts) not in (1, 12):
        raise ValueError(f"Podaj 1 kwotę albo 12 kwot na kolejne miesiące, a nie {len(amounts)}.")
    return amounts * 12 if len(amounts) == 1 else amounts


def yearly_payslips(
    amounts: list[Decimal], terms: Terms, rates: Rates, contract: Contract = EMPLOYMENT
) -> list[Payslip]:
    """Twelve months, each with the sums of the earlier ones. A month may have no pay."""
    terms.check(contract)
    so_far, result = YearToDate(), []
    for gross in twelve(amounts):
        slip = monthly_payslip(gross, terms, rates, so_far, contract) if gross else Payslip()
        result.append(slip)
        so_far = so_far.add(slip)
    if not so_far.gross:
        raise ValueError("Przynajmniej jeden miesiąc musi mieć kwotę większą od zera.")
    if so_far.base.income > rates.tax.income_max:
        raise ValueError(
            "Dochód ponad 1 000 000 zł rocznie nie jest obsługiwany (danina solidarnościowa)."
        )
    return result


def year_total(payslips: list[Payslip]) -> Payslip:
    """The sum of all fields."""
    if not payslips:
        raise ValueError("Brak miesięcy do zsumowania.")
    total = Payslip()
    for slip in payslips:
        total = _add(total, slip)
    return total
