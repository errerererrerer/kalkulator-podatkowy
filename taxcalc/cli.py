"""Command line in Polish: ``python -m taxcalc etat 8000``."""

import argparse
import re
import sys
from decimal import Decimal
from enum import Enum

from taxcalc import __version__
from taxcalc.business import (
    BusinessTerms,
    BusinessYear,
    SocialPlan,
    TaxForm,
    revenue_for_net,
    yearly_business,
)
from taxcalc.inverse import yearly_gross_for_net
from taxcalc.money import format_amount, parse_amount, parse_percent
from taxcalc.payroll import Payslip, twelve, year_total, yearly_payslips
from taxcalc.rates import Rates, available_years, rates_for
from taxcalc.settlement import yearly_settlement
from taxcalc.terms import Contract, ContractKind, Insurance, SavingsKind, SavingsPlan, Terms
from taxcalc.vat import add_vat, remove_vat

MONTHS = (
    "styczeń luty marzec kwiecień maj czerwiec lipiec sierpień wrzesień październik listopad "
    "grudzień"
).split()
CONTRACTS = {
    "etat": ContractKind.EMPLOYMENT,
    "zlecenie": ContractKind.MANDATE,
    "dzielo": ContractKind.SPECIFIC_WORK,
}
LABEL_WIDTH = 40
EXAMPLES = """przykłady:
  python -m taxcalc etat 8000
  python -m taxcalc etat 6000 --od-netto --rok 2026
  python -m taxcalc etat 12000 --kup50 80 --dojazd --miesiace
  python -m taxcalc zlecenie 5000 --ubezpieczenie student --mlody
  python -m taxcalc b2b 15000 --koszty 1000
  python -m taxcalc vat 123 --od-brutto

Opcje polecenia pokazuje na przykład: python -m taxcalc etat --pomoc"""
# argparse speaks English; the messages a user can meet are translated here
ERRORS = (
    (r"the following arguments are required: (.*)", r"Brakuje: \1. Opis pokaże --pomoc."),
    (r"unrecognized arguments: (.*)", r"Nieznana opcja albo zbędna wartość: \1."),
    (r"argument (\S+): expected .*", r"Opcja \1 ma za mało wartości, opis pokaże --pomoc."),
    (r"argument (\S+): ignored explicit argument .*", r"Opcja \1 nie przyjmuje wartości."),
    (r"argument \S+: invalid choice: '?([^' ]*)'?.*", r"Nie ma polecenia „\1”."),
)


class _Formatter(argparse.RawDescriptionHelpFormatter):
    """Help with a Polish prefix."""

    def add_usage(self, usage, actions, groups, prefix=None):
        super().add_usage(usage, actions, groups, "użycie: " if prefix is None else prefix)


class _Parser(argparse.ArgumentParser):
    """Parser with Polish help whose errors are raised as ``ValueError``."""

    def __init__(self, **kwargs):
        super().__init__(add_help=False, allow_abbrev=False, formatter_class=_Formatter, **kwargs)
        self.options = self.add_argument_group("opcje")
        self.options.add_argument("-h", "--pomoc", "--help", action="help", help="ta pomoc")

    def error(self, message):
        for pattern, polish in ERRORS:
            if re.fullmatch(pattern, message, re.DOTALL):
                raise ValueError(re.sub(pattern, polish, message, flags=re.DOTALL))
        raise ValueError("Nie rozumiem polecenia. Pomoc: python -m taxcalc --pomoc")


def _add_year_options(parser: _Parser) -> None:
    """Amounts and options common to everything but VAT."""
    parser.add_argument_group("kwoty").add_argument(
        "kwoty",
        nargs="+",
        metavar="KWOTA",
        help="1 kwota (stała co miesiąc) albo 12 kwot na kolejne miesiące; 0 to miesiąc bez pracy",
    )
    years = available_years()
    add = parser.options.add_argument
    add(
        "--rok",
        default=str(years[-1]),
        help=f"rok podatkowy: {', '.join(map(str, years))} (domyślnie {years[-1]})",
    )
    add("--od-netto", action="store_true", help="podane kwoty są na rękę, policz resztę")
    if parser.prog.split()[-1] != "dzielo":
        add("--bez-fp", action="store_true", help="bez składki na Fundusz Pracy")


def _add_contract_options(parser: _Parser, kind: ContractKind) -> None:
    """Options of employment, mandate and specific-work contracts."""
    _add_year_options(parser)
    add = parser.options.add_argument
    add("--miesiace", action="store_true", help="pokaż każdy miesiąc osobno")
    add(
        "--kwota-wolna",
        default="300",
        metavar="ZŁ",
        help="kwota zmniejszająca podatek z PIT-2 na miesiąc: 300, 150, 100 albo 0",
    )
    add(
        "--kup50",
        default="0",
        metavar="PROCENT",
        help="jaka część pensji ma 50%% kosztów autorskich, 0-100; "
        "100 to koszty równe 50%% podstawy, 50 to 25%%",
    )
    if kind is ContractKind.EMPLOYMENT:
        add("--dojazd", action="store_true", help="praca poza miejscem zamieszkania, koszty 300 zł")
        add("--bez-32", action="store_true", help="oświadczenie w PIT-2: nie pobieraj 32%% podatku")
    if kind is ContractKind.MANDATE:
        add(
            "--ubezpieczenie",
            default="pelne",
            metavar="RODZAJ",
            help="pelne, zdrowotne (masz inny etat) albo student (bez składek)",
        )
        add("--bez-chorobowej", action="store_true", help="bez dobrowolnej składki chorobowej")
    if kind is not ContractKind.SPECIFIC_WORK:
        add("--mlody", action="store_true", help="ulga dla młodych do 26 lat przez cały rok")
        add("--mlody-miesiace", metavar="N", help="ulga tylko przez pierwsze N miesięcy roku")
        for plan in SavingsKind:
            add(
                f"--{plan.value.lower()}",
                nargs=2,
                metavar=("PRACOWNIK", "PRACODAWCA"),
                help=f"wpłaty na {plan.value} w procentach",
            )


def _build_parser() -> _Parser:
    parser = _Parser(
        prog="python -m taxcalc",
        description="Kalkulator podatkowy: etat, zlecenie, dzieło, B2B i VAT.",
        epilog=EXAMPLES,
    )
    parser.options.add_argument(
        "--wersja", action="version", version=__version__, help="numer wersji"
    )
    commands = parser.add_subparsers(
        title="polecenia", dest="polecenie", metavar="POLECENIE", required=True
    )
    for name, title in (("etat", "umowa o pracę"), ("zlecenie", "zlecenie"), ("dzielo", "dzieło")):
        _add_contract_options(
            commands.add_parser(name, help=title, description=title), CONTRACTS[name]
        )
    title = "własna firma: skala i podatek liniowy obok siebie, kwoty bez VAT"
    business = commands.add_parser("b2b", help=title, description=title)
    _add_year_options(business)
    add = business.options.add_argument
    add("--koszty", default="0", metavar="ZŁ", help="koszty firmy na miesiąc, bez VAT")
    add("--zus", default="pelny", metavar="RODZAJ", help="pelny, preferencyjny albo ulga-na-start")
    vat = commands.add_parser("vat", help="kwota bez VAT i z VAT", description="netto i brutto")
    vat.add_argument_group("kwoty").add_argument("kwota", metavar="KWOTA", help="kwota netto")
    vat.options.add_argument("--stawka", default="23", help="23 (domyślnie), 8, 5 albo 0")
    vat.options.add_argument("--od-brutto", action="store_true", help="podana kwota zawiera VAT")
    return parser


def _whole(text: str, option: str) -> int:
    if not re.fullmatch(r"[0-9]{1,4}", text):
        raise ValueError(f"Opcja {option} wymaga liczby całkowitej, a nie „{text}”.")
    return int(text)


def _choice(kind: type[Enum], text: str, option: str):
    names = [item.value for item in kind]
    if text not in names:
        raise ValueError(f"Opcja {option} przyjmuje: {', '.join(names)}.")
    return kind(text)


def _line(label: str, value: Decimal) -> str:
    return f"  {label:<{LABEL_WIDTH}}{format_amount(value):>16}"


def _payslip_lines(slip: Payslip, plan: str) -> list[str]:
    """One line per amount; zero contributions, costs and savings are left out."""
    paid, base, savings = slip.contributions, slip.base, slip.savings
    optional = (
        ("Składka emerytalna", paid.pension),
        ("Składka rentowa", paid.disability),
        ("Składka chorobowa", paid.sickness),
        ("Składka zdrowotna", paid.health),
        (f"Wpłata pracownika na {plan}", savings.employee),
        (f"Wpłata pracodawcy na {plan}", savings.employer),
        ("Zwolnione z podatku (ulga dla młodych)", base.exempt),
        ("Koszty autorskie 50%", base.author_costs),
        ("Pozostałe koszty uzyskania przychodu", base.other_costs),
    )
    return [
        _line("Brutto", slip.gross),
        *(_line(label, value) for label, value in optional if value),
        _line("Zaliczka na podatek", slip.tax),
        _line("NA RĘKĘ", slip.net),
        _line("Koszt pracodawcy", slip.employer_cost),
    ]


def _month_table(slips: list[Payslip]) -> list[str]:
    def row(name, *cells):
        return f"  {name:<12}" + "".join(f"{cell:>16}" for cell in cells)

    return [
        row("Miesiąc", "Brutto", "Podatek", "Na rękę"),
        *(
            row(month, *map(format_amount, (slip.gross, slip.tax, slip.net)))
            for month, slip in zip(MONTHS, slips)
        ),
    ]


def _savings(args: argparse.Namespace) -> SavingsPlan | None:
    chosen = [(kind, getattr(args, kind.value.lower(), None)) for kind in SavingsKind]
    chosen = [(kind, rates) for kind, rates in chosen if rates]
    if len(chosen) > 1:
        raise ValueError("Wybierz PPK albo PPE, nie oba naraz.")
    return SavingsPlan(chosen[0][0], *map(parse_percent, chosen[0][1])) if chosen else None


def _relief_months(args: argparse.Namespace) -> int:
    months = getattr(args, "mlody_miesiace", None)
    if months is not None:
        return _whole(months, "--mlody-miesiace")
    return 12 if getattr(args, "mlody", False) else 0


def _contract(args: argparse.Namespace, rates: Rates) -> list[str]:
    """Result of employment, mandate and specific work."""
    kind = CONTRACTS[args.polecenie]
    contract = Contract(kind)
    if kind is ContractKind.MANDATE:
        insurance = _choice(Insurance, args.ubezpieczenie, "--ubezpieczenie")
        contract = Contract(kind, insurance, not args.bez_chorobowej)
    terms = Terms(
        commuting=getattr(args, "dojazd", False),
        reduction=parse_amount(args.kwota_wolna),
        low_rate_only=getattr(args, "bez_32", False),
        author_share=parse_percent(args.kup50),
        relief_months=_relief_months(args),
        savings=_savings(args),
        labour_fund=not getattr(args, "bez_fp", False),
    )
    amounts = twelve([parse_amount(text) for text in args.kwoty])
    if args.od_netto:
        amounts = yearly_gross_for_net(amounts, terms, rates, contract)
    slips = yearly_payslips(amounts, terms, rates, contract)
    settlement = yearly_settlement(slips, rates)
    plan = terms.savings.kind.value if terms.savings else ""
    lines = [f"Umowa: {kind.value}, rok {rates.year}"]
    if len(args.kwoty) == 1:
        lines += ["", "Styczeń", *_payslip_lines(slips[0], plan)]
    if args.miesiace or len(args.kwoty) == 12:
        lines += ["", *_month_table(slips)]
    lines += ["", "Cały rok", *_payslip_lines(year_total(slips), plan)]
    lines += ["", "Rozliczenie roczne (bez małżonka i innych ulg)"]
    lines.append(_line("Podatek należny", settlement.tax_due))
    refund = settlement.difference < 0
    label = "Zwrot podatku" if refund else "Dopłata podatku"
    return lines + [_line(label, abs(settlement.difference))]


def _business_row(label: str, values: list[Decimal]) -> str:
    return f"  {label:<28}" + "".join(f"{format_amount(value):>18}" for value in values)


def _business(args: argparse.Namespace, rates: Rates) -> list[str]:
    """Tax scale and flat tax side by side."""
    amounts = [parse_amount(text) for text in args.kwoty]
    if args.od_netto and len(amounts) != 1:
        raise ValueError("Przy B2B opcja --od-netto przyjmuje tylko jedną kwotę.")
    plan, costs = _choice(SocialPlan, args.zus, "--zus"), parse_amount(args.koszty)
    years: list[BusinessYear] = []
    for form in TaxForm:
        terms = BusinessTerms(costs, plan, form, not args.bez_fp)
        revenues = [revenue_for_net(amounts[0], terms, rates)] if args.od_netto else amounts
        years.append(yearly_business(revenues, terms, rates))
    rows = (
        ("Przychód bez VAT", "revenue"),
        ("Koszty firmy", "costs"),
        ("Składki społeczne", "social"),
        ("Składka zdrowotna", "health"),
        ("Podatek", "tax"),
        ("NA RĘKĘ", "net"),
    )
    lines = [f"B2B, rok {rates.year}, ZUS: {plan.value}"]
    for title, months in (("Cały rok", 1), ("Średnio w miesiącu", 12)):
        lines += ["", f"{title:<30}{'Skala 12/32%':>18}{'Liniowy 19%':>18}"]
        for label, name in rows:
            lines.append(_business_row(label, [getattr(year, name) / months for year in years]))
    return lines


def _vat(args: argparse.Namespace) -> list[str]:
    rate = _whole(args.stawka, "--stawka")
    result = (remove_vat if args.od_brutto else add_vat)(parse_amount(args.kwota), rate)
    return [
        _line("Netto", result.net),
        _line(f"VAT {rate}%", result.vat),
        _line("Brutto", result.gross),
    ]


def _run(argv: list[str] | None) -> list[str]:
    args = _build_parser().parse_args(argv)
    if args.polecenie == "vat":
        return _vat(args)
    rates = rates_for(_whole(args.rok, "--rok"))
    return (_business if args.polecenie == "b2b" else _contract)(args, rates)


def main(argv: list[str] | None = None) -> int:
    """Run the program: 0 after a result, 2 after wrong data."""
    try:
        lines = _run(argv)
    except ValueError as error:
        print(f"Błąd: {error}", file=sys.stderr)
        return 2
    print("\n".join(lines))
    return 0
