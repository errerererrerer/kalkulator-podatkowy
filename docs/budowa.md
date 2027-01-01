# Budowa programu

```mermaid
flowchart TD
    CLI["cli.py<br/>polecenia, opcje i wynik po polsku"]
    SRV["server.py<br/>serwer HTTP: adresy i błędy"]
    SRV --> API["api.py<br/>czyta żądanie, buduje odpowiedź JSON"]
    CLI --> INV["inverse.py<br/>od netto do brutto"]
    CLI --> PAY["payroll.py<br/>miesiąc i rok: etat, zlecenie, dzieło"]
    CLI --> SET["settlement.py<br/>rozliczenie roczne"]
    CLI --> BUS["business.py<br/>B2B"]
    CLI --> VAT["vat.py<br/>VAT"]
    API --> INV
    API --> PAY
    API --> SET
    API --> BUS
    API --> VAT
    INV --> PAY
    SET --> PAY
    BUS --> INV
    PAY --> SOC["social.py<br/>składki i koszt pracodawcy"]
    PAY --> TER["terms.py<br/>umowa i opcje podatkowe"]
    PAY --> RAT["rates.py<br/>wczytuje stawki"]
    BUS --> RAT
    RAT --> DATA[("data/2025.toml<br/>data/2026.toml<br/>data/2027.toml")]
```

Strzałka oznacza „korzysta z”. Schemat pokazuje najważniejsze połączenia. Kwoty zaokrągla i wypisuje `money.py`, używany prawie wszędzie.

Program ma dwa wejścia: `cli.py` dla terminala i `server.py` dla innych programów. Oba korzystają z tych samych obliczeń. `server.py` odbiera żądania, a `api.py` sprawdza ich pola i zamienia wynik na JSON. Adresy i pola opisuje [api.pl.md](api.pl.md).

Program używa tylko biblioteki standardowej Pythona. Kwoty są typu `Decimal`, więc nie ma błędów zaokrągleń liczb zmiennoprzecinkowych.

## Jak dodać kolejny rok

1. Skopiuj `taxcalc/data/2027.toml` jako `taxcalc/data/2028.toml`.
2. Wpisz nowe stawki i linki do źródeł.
3. Uruchom `python3 -m taxcalc etat 8000 --rok 2028`.

Kodu nie trzeba zmieniać. Nowy rok sam pojawi się na liście i stanie się domyślny. Gdy w pliku czegoś brakuje, program poda nazwę pola. Test `test_known_and_unknown_years` sprawdza listę lat, więc dopisz w nim nowy rok.

## Testy

```
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/pytest
```

Testy porównują wyniki z kwotami z osobnego skryptu oraz z kilkoma przykładami opublikowanymi w serwisach kadrowych. Testy API sprawdzają też błędne żądania i prawdziwe połączenie z serwerem.

Przed wysłaniem zmian uruchom też `black .` i `pylint taxcalc tests`.
