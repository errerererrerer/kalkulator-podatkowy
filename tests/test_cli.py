"""The program as the user sees it."""

import runpy
import sys

import pytest

from taxcalc.cli import main

MONTH_OF_8000 = """Umowa: etat, rok 2026

Styczeń
  Brutto                                        8000,00 zł
  Składka emerytalna                             780,80 zł
  Składka rentowa                                120,00 zł
  Składka chorobowa                              196,00 zł
  Składka zdrowotna                              621,29 zł
  Pozostałe koszty uzyskania przychodu           250,00 zł
  Zaliczka na podatek                            498,00 zł
  NA RĘKĘ                                       5783,91 zł
  Koszt pracodawcy                              9638,40 zł

Cały rok
"""


def test_full_month(capsys):
    assert main(["etat", "8000", "--rok", "2026"]) == 0
    assert capsys.readouterr().out.startswith(MONTH_OF_8000)


@pytest.mark.parametrize(
    "command, expected",
    [
        ("etat 8000", "rok 2027|69406,92|Dopłata podatku"),
        ("etat 15000 --miesiace", "październik|9168,58"),
        ("etat 15000 --bez-32", "126666,96|6467,00"),
        ("etat 6000 --od-netto", "8317,21"),
        ("etat 8000 --dojazd", "5789,91"),
        ("etat 8000 --kwota-wolna 150", "5633,91"),
        ("etat 8000 --kup50 50", "1725,80|5990,91"),
        ("etat 8000 --mlody", "74884,92|Zwrot podatku"),
        ("etat 8000 --mlody-miesiace 6", "72394,92"),
        ("etat 8000 --ppk 2 1,5", "na PPK|5608,91"),
        ("etat 8000 --ppe 0 3,5", "na PPE|5749,91"),
        ("etat 8000 --bez-fp", "9434,40"),
        ("etat" + " 8000" * 11 + " 30000", "grudzień|20781,17|84404,18"),
        ("zlecenie 5000", "3812,19"),
        ("zlecenie 5000 --bez-chorobowej", "3911,67"),
        ("zlecenie 5000 --ubezpieczenie zdrowotne", "4370,00"),
        ("zlecenie 5000 --ubezpieczenie student --mlody", "60000,00"),
        ("dzielo 5000", "4820,00"),
        ("b2b 15000 --koszty 1000 --rok 2027", "112190,48|110442,92"),
        ("b2b 10000 --koszty 1000 --od-netto", "16103,07|16033,93"),
        ("b2b 5000 --koszty 4000 --zus preferencyjny", "1028,76"),
        ("vat 100", "123,00"),
        ("vat 100 --stawka 8 --od-brutto", "92,59"),
    ],
)
def test_results(capsys, command, expected):
    assert main(command.split()) == 0
    output = capsys.readouterr().out
    for text in expected.split("|"):
        assert text in output


def test_specific_work_has_no_contributions(capsys):
    main(["dzielo", "5000"])
    assert "Składka" not in capsys.readouterr().out


@pytest.mark.parametrize(
    "command, message",
    [
        ("", "Brakuje"),
        ("etat", "Brakuje"),
        ("auto 5", "Nie ma polecenia „auto”"),
        ("etat abc", "nie jest poprawna kwota"),
        ("etat 8000 9000", "12 kwot"),
        ("etat 8000 --kup50 101", "od 0 do 100"),
        ("etat 8000 --rok 2024", "Brak stawek na rok 2024"),
        ("etat 8000 --rok x", "liczby całkowitej"),
        ("etat 8000 --kwota-wolna 200", "300, 150, 100 albo 0"),
        ("etat 8000 --ppk 2", "za mało wartości"),
        ("etat 8000 --ppk 2 9", "1,5–4%"),
        ("etat 8000 --ppk 2 1,5 --ppe 0 3", "PPK albo PPE"),
        ("etat 8000 --dojazd=1", "nie przyjmuje wartości"),
        ("dzielo 5000 --mlody", "--mlody"),
        ("dzielo 5000 --dojazd", "--dojazd"),
        ("zlecenie 5000 --ubezpieczenie inne", "pelne, zdrowotne, student"),
        ("b2b 15000 --zus inny", "ulga-na-start"),
        ("b2b --od-netto 1 2", "tylko jedną"),
        ("vat 100 --stawka 22", "22%"),
    ],
)
def test_errors_are_one_polish_line(capsys, command, message):
    assert main(command.split()) == 2
    captured = capsys.readouterr()
    assert message in captured.err and captured.err.count("\n") == 1 and not captured.out


@pytest.mark.parametrize("command", ["--pomoc", "etat --pomoc", "b2b -h", "vat -h"])
def test_help_is_polish(capsys, command):
    with pytest.raises(SystemExit) as stop:
        main(command.split())
    output = capsys.readouterr().out
    assert stop.value.code == 0
    assert output.startswith("użycie: python -m taxcalc")
    assert "usage" not in output and "options" not in output


def test_module_entry(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["taxcalc", "vat", "100"])
    with pytest.raises(SystemExit) as stop:
        runpy.run_module("taxcalc", run_name="__main__")
    assert stop.value.code == 0 and "123,00 zł" in capsys.readouterr().out
