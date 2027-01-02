# Budowa programu

```mermaid
flowchart TD
    CLI["cli.py<br/>polecenia, opcje i wynik po polsku"]
    SRV["server.py<br/>serwer HTTP: adresy i błędy"]
    APP["android/<br/>aplikacja na telefon"] --> BRI["bridge.py<br/>most: tekst JSON w obie strony"]
    SRV --> API["api.py<br/>czyta żądanie, buduje odpowiedź JSON"]
    BRI --> API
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

Program ma trzy wejścia: `cli.py` dla terminala, `server.py` dla innych programów i `bridge.py` dla aplikacji na Androida. Wszystkie korzystają z tych samych obliczeń. `server.py` i `bridge.py` odbierają żądania, a `api.py` sprawdza ich pola i zamienia wynik na JSON. Wspólne czytanie JSON i kody błędów są w `requests.py`. Adresy i pola opisuje [api.pl.md](api.pl.md).

Obliczenia używają tylko biblioteki standardowej Pythona. Kwoty są typu `Decimal`, więc nie ma błędów zaokrągleń liczb zmiennoprzecinkowych.

## Jak dodać kolejny rok

1. Skopiuj `taxcalc/data/2027.toml` jako `taxcalc/data/2028.toml`.
2. Wpisz nowe stawki i linki do źródeł.
3. Uruchom `python3 -m taxcalc etat 8000 --rok 2028`.

Kodu nie trzeba zmieniać. Nowy rok sam pojawi się na liście i stanie się domyślny. Gdy w pliku czegoś brakuje, program poda nazwę pola. Testy `test_known_and_unknown_years` i te w `test_bridge.py` sprawdzają listę lat, więc dopisz w nich nowy rok. Aplikacja na Androida dostanie nowy rok dopiero w nowym APK.

## Aplikacja na Androida

Folder `android/` to projekt Gradle w Kotlinie, z ekranami w Jetpack Compose. Obliczeń w nim nie ma: [Chaquopy](https://chaquo.com/chaquopy/) uruchamia w aplikacji Pythona, a Gradle przy każdym budowaniu kopiuje do niej folder `taxcalc`.

| Folder w `android/app/src/main/java/…/kalkulator` | Co zawiera |
| --- | --- |
| `calc` | formularze, żądania do mostu i czytanie wyników |
| `form` | liczenie po zmianie formularza i wspólne części ekranów |
| `salary`, `business`, `vat` | zakładki Umowa, B2B i VAT |

Most to funkcja `answer(kind, body)` z `bridge.py`. `kind` to `contract`, `business`, `vat` albo `years`, a `body` to ten sam JSON co w [API](api.pl.md). Zwraca tekst JSON z wynikiem albo z błędem. Kwoty są tekstem przez całą drogę, więc aplikacja niczego nie zaokrągla.

Plik `tests/phone_cases.json` pilnuje, żeby obie strony się zgadzały. Test w Kotlinie sprawdza, że ekran tworzy zapisane tam żądania, a test w Pythonie, że dają zapisane wyniki.

### Budowanie

Potrzebne są JDK 21, Android SDK (platforma 37.0 i build-tools 36.0.0) oraz Python 3.13. Ustaw `JAVA_HOME` i `ANDROID_HOME`, a potem:

```
cd android
./gradlew testDebugUnitTest lintDebug assembleDebug
```

APK do własnych prób będzie w `app/build/outputs/apk/debug`. Jeśli Gradle nie znajdzie Pythona 3.13, podaj jego ścieżkę w zmiennej `KALKULATOR_PYTHON` albo jako `python.build` w pliku `android/local.properties`.

Podpisany APK buduje `./build-release.sh <plik.apk>`. Potrzebuje folderu z kluczem `release.p12` (alias `kalkulator`), hasłem w pliku `password` i skrótem SHA-256 certyfikatu w pliku `certificate-sha256`. Folder podaj w zmiennej `KALKULATOR_SIGNING`. Nigdy nie dodawaj go do repozytorium. Android przyjmie aktualizację tylko z tym samym kluczem co poprzednia wersja.

## Testy

```
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/pytest
```

Testy porównują wyniki z kwotami z osobnego skryptu oraz z kilkoma przykładami opublikowanymi w serwisach kadrowych. Testy API sprawdzają też błędne żądania i prawdziwe połączenie z serwerem.

Przed wysłaniem zmian uruchom też `black .` i `pylint taxcalc tests`.
