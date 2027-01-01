"""JSON-friendly contract calculations and request validation."""

from decimal import Decimal
from enum import Enum
from typing import TypeVar

from taxcalc.business import (
    BusinessTerms,
    BusinessYear,
    SocialPlan,
    TaxForm,
    revenue_for_net,
    yearly_business,
)
from taxcalc.inverse import yearly_gross_for_net
from taxcalc.money import parse_amount, parse_percent, to_grosz
from taxcalc.payroll import Payslip, year_total, yearly_payslips
from taxcalc.rates import Rates, available_years, rates_for
from taxcalc.settlement import Settlement, yearly_settlement
from taxcalc.terms import Contract, ContractKind, Insurance, SavingsKind, SavingsPlan, Terms
from taxcalc.vat import add_vat, remove_vat

EnumT = TypeVar("EnumT", bound=Enum)

CONTRACT_FIELDS = {
    "kind",
    "amounts",
    "year",
    "from_net",
    "commuting",
    "reduction",
    "low_rate_only",
    "author_percent",
    "relief_months",
    "savings",
    "labour_fund",
    "insurance",
    "sickness",
}
SAVINGS_FIELDS = {"plan", "employee_percent", "employer_percent"}
BUSINESS_FIELDS = {"amounts", "year", "from_net", "costs", "social", "labour_fund"}
VAT_FIELDS = {"amount", "rate", "from_gross"}
BUSINESS_AMOUNT_FIELDS = ("revenue", "costs", "social", "health", "tax", "net")
# a number further from 1 keeps its exponent: 1e9999999999 written out would take all the memory
MAX_EXPONENT = 20


class RequestError(ValueError):
    """A request field is missing, unknown, or has the wrong type."""


def money(value: Decimal) -> str:
    """Return a rounded amount with two decimal places."""
    return f"{to_grosz(value):.2f}"


def _error(field: str, message: str) -> RequestError:
    return RequestError(f"{field}: {message}")


def _validate(
    data: dict,
    allowed: set[str] | None = None,
    required: tuple[str, ...] = ("kind", "amounts"),
) -> None:
    if not isinstance(data, dict):
        raise _error("request", "expected an object")
    allowed = CONTRACT_FIELDS if allowed is None else allowed
    for field in data:
        if field not in allowed:
            raise _error(str(field), "unknown field")
    for field in required:
        if field not in data:
            raise _error(field, "required")


def _enum(value: object, enum_type: type[EnumT], field: str) -> EnumT:
    if not isinstance(value, str):
        raise _error(field, "expected a name")
    for item in enum_type:
        if item.name.lower() == value:
            return item
    raise _error(field, "unknown name")


def _boolean(value: object, field: str) -> bool:
    if not isinstance(value, bool):
        raise _error(field, "expected a boolean")
    return value


def _integer(value: object, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise _error(field, "expected an integer")
    return value


def _number_text(value: object, field: str) -> str:
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise _error(field, "expected a number")
    if isinstance(value, Decimal) and abs(value.adjusted()) <= MAX_EXPONENT:
        return format(value, "f")
    return str(value)


def _amount(value: object, field: str) -> Decimal:
    return parse_amount(_number_text(value, field))


def _percent(value: object, field: str) -> Decimal:
    return parse_percent(_number_text(value, field))


def _amounts(data: dict) -> list[Decimal]:
    raw = data["amounts"]
    if not isinstance(raw, list):
        raise _error("amounts", "expected a list")
    return [_amount(value, "amounts") for value in raw]


def _year(data: dict) -> int:
    if "year" not in data:
        return available_years()[-1]
    return _integer(data["year"], "year")


def _contract(data: dict) -> Contract:
    kind = _enum(data["kind"], ContractKind, "kind")
    if kind is ContractKind.SPECIFIC_WORK:
        for field in ("insurance", "sickness", "labour_fund"):
            if field in data:
                raise _error(field, "not allowed for specific_work")
    insurance = _enum(data.get("insurance", "full"), Insurance, "insurance")
    sickness = _boolean(data.get("sickness", True), "sickness")
    return Contract(kind, insurance, sickness)


def _savings(data: dict) -> SavingsPlan | None:
    raw = data.get("savings")
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise _error("savings", "expected an object")
    for field in raw:
        if field not in SAVINGS_FIELDS:
            raise _error(f"savings.{field}", "unknown field")
    for field in SAVINGS_FIELDS:
        if field not in raw:
            raise _error(f"savings.{field}", "required")
    kind = _enum(raw["plan"], SavingsKind, "savings.plan")
    employee = _percent(raw["employee_percent"], "savings.employee_percent")
    employer = _percent(raw["employer_percent"], "savings.employer_percent")
    return SavingsPlan(kind, employee, employer)


def _terms(data: dict) -> Terms:
    return Terms(
        commuting=_boolean(data.get("commuting", False), "commuting"),
        reduction=_amount(data.get("reduction", "300"), "reduction"),
        low_rate_only=_boolean(data.get("low_rate_only", False), "low_rate_only"),
        author_share=_percent(data.get("author_percent", "0"), "author_percent"),
        relief_months=_integer(data.get("relief_months", 0), "relief_months"),
        savings=_savings(data),
        labour_fund=_boolean(data.get("labour_fund", True), "labour_fund"),
    )


def _payslip_result(slip: Payslip) -> dict[str, str]:
    contributions = slip.contributions
    base = slip.base
    savings = slip.savings
    return {
        "gross": money(slip.gross),
        "pension": money(contributions.pension),
        "disability": money(contributions.disability),
        "sickness": money(contributions.sickness),
        "health": money(contributions.health),
        "tax": money(slip.tax),
        "net": money(slip.net),
        "employer_cost": money(slip.employer_cost),
        "exempt": money(base.exempt),
        "author_costs": money(base.author_costs),
        "other_costs": money(base.other_costs),
        "employee_savings": money(savings.employee),
        "employer_savings": money(savings.employer),
    }


def _settlement_result(settlement: Settlement) -> dict[str, str]:
    return {
        "income": money(settlement.income),
        "tax_due": money(settlement.tax_due),
        "advances": money(settlement.advances),
        "difference": money(settlement.difference),
    }


def contract_result(data: dict) -> dict:
    """Validate a contract request and return its yearly calculation."""
    _validate(data)
    contract = _contract(data)
    terms = _terms(data)
    year = _year(data)
    amounts = _amounts(data)
    from_net = _boolean(data.get("from_net", False), "from_net")
    rates = rates_for(year)
    if from_net:
        amounts = yearly_gross_for_net(amounts, terms, rates, contract)
    slips = yearly_payslips(amounts, terms, rates, contract)
    total = year_total(slips)
    settlement = yearly_settlement(slips, rates)
    return {
        "kind": contract.kind.name.lower(),
        "year": year,
        "months": [_payslip_result(slip) for slip in slips],
        "total": _payslip_result(total),
        "settlement": _settlement_result(settlement),
    }


def _business_terms(data: dict, social: SocialPlan, form: TaxForm) -> BusinessTerms:
    return BusinessTerms(
        costs=_amount(data.get("costs", "0"), "costs"),
        plan=social,
        form=form,
        labour_fund=_boolean(data.get("labour_fund", True), "labour_fund"),
    )


def _business_amounts(result: BusinessYear) -> dict[str, dict[str, str]]:
    yearly = {field: money(getattr(result, field)) for field in BUSINESS_AMOUNT_FIELDS}
    monthly = {field: money(getattr(result, field) / 12) for field in BUSINESS_AMOUNT_FIELDS}
    return {"year": yearly, "month": monthly}


def _business_form(
    amounts: list[Decimal], terms: BusinessTerms, rates: Rates, from_net: bool
) -> dict[str, dict[str, str]]:
    if from_net:
        amounts = [revenue_for_net(amounts[0], terms, rates)]
    return _business_amounts(yearly_business(amounts, terms, rates))


def business_result(data: dict) -> dict:
    """Validate a business request and return both tax forms."""
    _validate(data, BUSINESS_FIELDS, ("amounts",))
    year = _year(data)
    amounts = _amounts(data)
    from_net = _boolean(data.get("from_net", False), "from_net")
    if from_net and len(amounts) != 1:
        raise _error("amounts", "expected exactly one amount when from_net is true")
    rates = rates_for(year)
    social = _enum(data.get("social", "full"), SocialPlan, "social")
    return {
        "year": year,
        "social": social.name.lower(),
        "scale": _business_form(
            amounts, _business_terms(data, social, TaxForm.SCALE), rates, from_net
        ),
        "flat": _business_form(
            amounts, _business_terms(data, social, TaxForm.FLAT), rates, from_net
        ),
    }


def vat_result(data: dict) -> dict:
    """Validate a VAT request and convert the amount in either direction."""
    _validate(data, VAT_FIELDS, ("amount",))
    amount = _amount(data["amount"], "amount")
    rate = _integer(data.get("rate", 23), "rate")
    from_gross = _boolean(data.get("from_gross", False), "from_gross")
    result = remove_vat(amount, rate) if from_gross else add_vat(amount, rate)
    return {
        "net": money(result.net),
        "vat": money(result.vat),
        "gross": money(result.gross),
        "rate": rate,
    }


def years_result() -> dict:
    """Return the available tax years and the default year."""
    years = available_years()
    return {"years": years, "default": years[-1]}
