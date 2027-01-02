# Kalkulator podatkowy

Liczy, ile zostaje na rękę z etatu, zlecenia, umowy o dzieło i B2B, oraz przelicza VAT. Zna stawki na lata 2025, 2026 i 2027. Działa jako aplikacja na Androida, w terminalu i jako API dla innych programów, bez internetu.

To pomoc w liczeniu, a nie porada podatkowa.

## Jak to działa

```mermaid
flowchart TD
    A["Podajesz kwotę i opcje"] --> B{"Co liczysz?"}
    B -->|"etat, zlecenie, dzieło"| C{"Kwota brutto czy na rękę?"}
    C -->|"brutto"| E["12 miesięcy po kolei:<br/>składki, koszty, ulgi, podatek"]
    C -->|"na rękę"| D["Program szuka kwoty brutto"]
    D --> E
    E --> F["Rozliczenie roczne:<br/>dopłata albo zwrot"]
    B -->|"B2B"| G["ZUS, zdrowotna i podatek za rok:<br/>skala i liniowy obok siebie"]
    B -->|"VAT"| H["Netto, VAT i brutto"]
    S[("Stawki roku<br/>2025, 2026, 2027")] --> E
    S --> G
    F --> W["Wynik"]
    G --> W
    H --> W
```

Dokładny opis jest w folderze docs:

- [Jak program liczy](docs/jak-liczy.md): składki, koszty, podatek i ulgi krok po kroku
- [Przykłady z wynikami](docs/przyklady.md)
- [API dla innych programów](docs/api.pl.md): adresy, pola i błędy
- [Budowa programu](docs/budowa.md): pliki, aplikacja na Androida, dodawanie nowego roku, testy

## Aplikacja na Androida

Aplikacja ma trzy zakładki:

- **Umowa**: etat, zlecenie i dzieło, od kwoty brutto albo na rękę. Pokazuje jeden miesiąc, tabelę 12 miesięcy, cały rok i rozliczenie. Możesz wpisać inną kwotę w każdym miesiącu. Pod kwotą są te same opcje co w terminalu.
- **B2B**: skala i podatek liniowy obok siebie, na miesiąc i na rok.
- **VAT**: 23, 8, 5 i 0%, w obie strony.

Liczy na telefonie. Nie ma dostępu do internetu i nie wysyła wpisanych kwot.

Potrzebny jest telefon z Androidem 9 lub nowszym i procesorem arm64, czyli prawie każdy z ostatnich lat.

### Instalacja

1. Pobierz na telefon plik `kalkulator-0.3.0.apk` z zakładki „Releases” tego repozytorium. Jeśli go tam nie ma, zbuduj go sam.
2. Otwórz plik. Przy pierwszej instalacji Android zapyta o zgodę na instalowanie aplikacji z tego źródła.
3. Nowszą wersję zainstaluj tak samo. Zastąpi poprzednią.

Aplikacja nie aktualizuje się sama. Stawki na kolejny rok przychodzą z nowym plikiem APK.

Jak zbudować APK ze źródeł, opisuje [docs/budowa.md](docs/budowa.md#aplikacja-na-androida).

## Terminal

Potrzebny jest Python 3.11 lub nowszy. Pobierz program (zielony przycisk „Code”, potem „Download ZIP”), rozpakuj go i w jego folderze wpisz:

```
python3 -m taxcalc etat 8000
```

Wynik zaczyna się tak:

```
Umowa: etat, rok 2027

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
```

Jedna kwota oznacza to samo wynagrodzenie co miesiąc. Dla zmiennego wynagrodzenia podaj 12 kwot na kolejne miesiące (0 to miesiąc bez pracy).

## Przykłady

| Co chcesz policzyć | Polecenie |
| --- | --- |
| Etat, 8000 zł brutto | `python3 -m taxcalc etat 8000` |
| Jakie brutto daje 6000 zł na rękę | `python3 -m taxcalc etat 6000 --od-netto` |
| Etat w 2026 roku, miesiąc po miesiącu | `python3 -m taxcalc etat 15000 --rok 2026 --miesiace` |
| 80% pensji z kosztami autorskimi 50% | `python3 -m taxcalc etat 12000 --kup50 80` |
| Student do 26 lat na zleceniu | `python3 -m taxcalc zlecenie 5000 --ubezpieczenie student --mlody` |
| Umowa o dzieło | `python3 -m taxcalc dzielo 5000` |
| B2B, skala i liniowy obok siebie | `python3 -m taxcalc b2b 15000 --koszty 1000` |
| Kwota netto z faktury 123 zł | `python3 -m taxcalc vat 123 --od-brutto` |

## Opcje

| Opcja | Gdzie | Znaczenie |
| --- | --- | --- |
| `--rok 2026` | wszystko oprócz VAT | rok podatkowy, domyślnie najnowszy |
| `--od-netto` | wszystko oprócz VAT | podane kwoty są na rękę |
| `--miesiace` | etat, zlecenie, dzieło | tabela z każdym miesiącem |
| `--kwota-wolna 300` | etat, zlecenie, dzieło | kwota zmniejszająca podatek z PIT-2: 300, 150, 100 albo 0 zł miesięcznie |
| `--kup50 100` | etat, zlecenie, dzieło | jaka część wynagrodzenia ma 50% kosztów: 100 to koszty równe 50% podstawy, 50 to 25% podstawy, 0 to brak |
| `--dojazd` | etat | praca poza miejscem zamieszkania: koszty 300 zł zamiast 250 zł |
| `--bez-32` | etat | oświadczenie w PIT-2, żeby nie pobierać 32% podatku w ciągu roku |
| `--mlody` | etat, zlecenie | ulga dla młodych do 26 lat przez cały rok |
| `--mlody-miesiace 6` | etat, zlecenie | ulga tylko przez pierwsze 6 miesięcy |
| `--ppk 2 1,5` | etat, zlecenie | wpłaty na PPK w procentach: pracownik, pracodawca |
| `--ppe 0 3,5` | etat, zlecenie | wpłaty na PPE w procentach: pracownik, pracodawca |
| `--bez-fp` | etat, zlecenie, B2B | bez Funduszu Pracy (kobiety od 55 lat, mężczyźni od 60 lat); przy etacie i zleceniu także bez FGŚP |
| `--ubezpieczenie` | zlecenie | `pelne`, `zdrowotne` (masz inny etat) albo `student` |
| `--bez-chorobowej` | zlecenie | bez dobrowolnej składki chorobowej |
| `--koszty 1000` | B2B | koszty firmy na miesiąc, bez VAT |
| `--zus` | B2B | `pelny`, `preferencyjny` albo `ulga-na-start` |
| `--stawka 8` | VAT | 23, 8, 5 albo 0 |
| `--od-brutto` | VAT | podana kwota zawiera VAT |

## API dla innych programów

Inny program na tym samym komputerze może wysłać kwotę i opcje, a dostanie wynik w formacie JSON. Uruchom serwer:

```
python3 -m taxcalc.server
```

Działa pod adresem `http://127.0.0.1:8660`, dopóki nie wciśniesz Ctrl+C. Ile wynosi netto z faktury na 123 zł:

```
curl -X POST http://127.0.0.1:8660/v1/vat -d '{"amount": "123", "from_gross": true}'
```

Odpowiedź:

```
{"net": "100.00", "vat": "23.00", "gross": "123.00", "rate": 23}
```

Wszystkie adresy i pola opisuje [docs/api.pl.md](docs/api.pl.md).

## Czego program nie uwzględnia

- Zakłada cały rok u jednego pracodawcy, bez zwolnień chorobowych i urlopów. Nie obsługuje zlecenia u własnego pracodawcy.
- Wpłatę pracodawcy na PPK albo PPE opodatkowuje w tym samym miesiącu i nie pilnuje rocznych limitów wpłat.
- Koszty autorskie razem z przychodem objętym ulgą dla młodych mają limit 120 000 zł rocznie. Powyżej niego ta część wynagrodzenia nie ma kosztów.
- Składka wypadkowa to 1,67% przez cały rok. W większych firmach może być inna.
- B2B to skala i podatek liniowy, bez ryczałtu, z dobrowolną składką chorobową. Składkę zdrowotną liczy od dochodu z tego samego miesiąca, a nie z poprzedniego.
- Rozliczenie roczne jest indywidualne. Wspólne z małżonkiem może dać mniejszy podatek.
- Dochód ponad 1 000 000 zł rocznie jest odrzucany, bo dochodzi danina solidarnościowa.
- Podatek zaokrągla się do pełnych złotych, więc kilka kwot brutto może dawać to samo na rękę. Przy `--od-netto` program podaje jedną z nich.

## Licencja

MIT, zobacz plik [LICENSE](LICENSE). Aplikacja na Androida zawiera też Pythona, Chaquopy, Jetpack Compose i inne składniki. Ich licencje są w pliku [licenses.txt](android/app/src/main/assets/licenses.txt), który jest też w APK. Historia zmian i znane błędy są w [CHANGELOG.md](CHANGELOG.md).
