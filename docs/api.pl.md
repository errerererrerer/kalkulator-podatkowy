# Lokalne API kalkulatora podatkowego
[English version](api.md)
## Uruchomienie serwera
Uruchom z katalogu repozytorium, używając Pythona 3.11 lub nowszego:
`python3 -m taxcalc.server`
Serwer nasłuchuje wyłącznie na `127.0.0.1:8660`. Opcja `--port` pozwala wybrać inny port:
`python3 -m taxcalc.server --port 8661`
Zatrzymaj serwer przez Ctrl+C. Nie są potrzebne konto, hasło, obsługa CORS, rejestr żądań ani zewnętrzna biblioteka.
## Zasady JSON
Każda odpowiedź ma nagłówek `Content-Type: application/json` oraz `Content-Length` równy długości treści w bajtach. Odpowiedzi używają domyślnego kodowania `json.dumps`, więc znaki spoza ASCII i niesparowane surrogaty są kodowane jako sekwencje escape. Treść żądania musi być obiektem JSON i nie może przekraczać 65536 bajtów (`MAX_BODY`). Liczby JSON są odczytywane bez binarnych zmiennoprzecinkowych; pola kwot i procentów akceptują także tekst z kropką lub przecinkiem. Kwoty w odpowiedziach są tekstami z kropką i dwoma miejscami po przecinku.
## GET /v1/health
Zwraca `status` (wartość `ok`) i `version` (wartość `taxcalc.__version__`).
`curl -sS http://127.0.0.1:8660/v1/health`
Odpowiedź: `{"status": "ok", "version": "0.3.0"}`
## GET /v1/years
Zwraca `years`, czyli listę z `available_years()`, oraz `default`, czyli ostatni dostępny rok.
`curl -sS http://127.0.0.1:8660/v1/years`
Odpowiedź: `{"years": [2025, 2026, 2027], "default": 2027}`
## POST /v1/contract
Oblicza 12 miesięcznych pasków wynagrodzenia, roczną sumę i roczne rozliczenie.
Pola żądania:
| Pole | Wymagane lub domyślne | Znaczenie |
| --- | --- | --- |
| `kind` | wymagane | `employment`, `mandate` albo `specific_work` |
| `amounts` | wymagane | Lista 1 lub 12 miesięcznych kwot brutto; jedna kwota powtarza się w każdym miesiącu |
| `year` | ostatni dostępny rok | Rok podatkowy |
| `from_net` | `false` | Traktuje `amounts` jako kwoty na rękę i oblicza brutto |
| `commuting` | `false` | Stosuje koszty dojazdu |
| `reduction` | `"300"` | Miesięczne zmniejszenie podatku |
| `low_rate_only` | `false` | Stosuje tylko niższą stawkę podatku |
| `author_percent` | `"0"` | Procent kosztów autorskich |
| `relief_months` | `0` | Liczba początkowych miesięcy ulgi |
| `savings` | `null` | `null` albo obiekt z wymaganymi polami `plan` (`ppk` albo `ppe`), `employee_percent` i `employer_percent` |
| `labour_fund` | `true` | Uwzględnia składki Funduszu Pracy |
| `insurance` | `full` | `full`, `health_only` albo `student`; niedozwolone dla `specific_work` |
| `sickness` | `true` | Uwzględnia ubezpieczenie chorobowe; niedozwolone dla `specific_work` |
Pole `labour_fund` jest także niedozwolone dla `specific_work`. Nieznane pola i brak wymaganych pól są błędem.
Odpowiedź zawiera `kind`, `year`, `months`, `total` i `settlement`. `months` ma 12 obiektów. Każdy miesiąc i `total` mają pola `gross`, `pension`, `disability`, `sickness`, `health`, `tax`, `net`, `employer_cost`, `exempt`, `author_costs`, `other_costs`, `employee_savings` i `employer_savings`. `total` jest roczną sumą. `settlement` ma pola `income`, `tax_due`, `advances` i `difference`; dodatnia wartość `difference` oznacza dopłatę, a ujemna zwrot.
```bash
curl -sS -X POST http://127.0.0.1:8660/v1/contract \
  -H 'Content-Type: application/json' \
  -d '{"kind":"employment","amounts":[8000],"year":2027}'
```
Odpowiedź (skrócona: właściwa tablica `months` ma 12 obiektów; pokazano pierwszy obiekt, a `total` i `settlement` pochodzą z tej samej odpowiedzi): `{"kind": "employment", "year": 2027, "months": [{"gross": "8000.00", "pension": "780.80", "disability": "120.00", "sickness": "196.00", "health": "621.29", "tax": "498.00", "net": "5783.91", "employer_cost": "9638.40", "exempt": "0.00", "author_costs": "0.00", "other_costs": "250.00", "employee_savings": "0.00", "employer_savings": "0.00"}], "total": {"gross": "96000.00", "pension": "9369.60", "disability": "1440.00", "sickness": "2352.00", "health": "7455.48", "tax": "5976.00", "net": "69406.92", "employer_cost": "115660.80", "exempt": "0.00", "author_costs": "0.00", "other_costs": "3000.00", "employee_savings": "0.00", "employer_savings": "0.00"}, "settlement": {"income": "79838.00", "tax_due": "5981.00", "advances": "5976.00", "difference": "5.00"}}`
## POST /v1/business
Oblicza obie formy opodatkowania dla 1 lub 12 miesięcznych przychodów bez VAT.
| Pole | Wymagane lub domyślne | Znaczenie |
| --- | --- | --- |
| `amounts` | wymagane | Lista 1 lub 12 miesięcznych przychodów bez VAT |
| `year` | ostatni dostępny rok | Rok podatkowy |
| `from_net` | `false` | Traktuje jedną kwotę jako średni miesięczny dochód na rękę i osobno oblicza przychód dla każdej formy |
| `costs` | `"0"` | Miesięczne koszty firmy bez VAT |
| `social` | `full` | `full`, `preferential` albo `start_relief` |
| `labour_fund` | `true` | Uwzględnia Fundusz Pracy dla `full` |
Odpowiedź ma pola `year`, `social`, `scale` i `flat`. Każda forma ma obiekty `year` i `month` z polami `revenue`, `costs`, `social`, `health`, `tax` i `net`. Wartości `month` to wartości roczne podzielone przez 12.
```bash
curl -sS -X POST http://127.0.0.1:8660/v1/business \
  -H 'Content-Type: application/json' \
  -d '{"amounts":[15000],"year":2027,"costs":1000}'
```
Odpowiedź: `{"year": 2027, "social": "full", "scale": {"year": {"revenue": "180000.00", "costs": "12000.00", "social": "24625.80", "health": "12903.72", "tax": "18280.00", "net": "112190.48"}, "month": {"revenue": "15000.00", "costs": "1000.00", "social": "2052.15", "health": "1075.31", "tax": "1523.33", "net": "9349.21"}}, "flat": {"year": {"revenue": "180000.00", "costs": "12000.00", "social": "24625.80", "health": "7025.28", "tax": "25906.00", "net": "110442.92"}, "month": {"revenue": "15000.00", "costs": "1000.00", "social": "2052.15", "health": "585.44", "tax": "2158.83", "net": "9203.58"}}}`
## POST /v1/vat
| Pole | Wymagane lub domyślne | Znaczenie |
| --- | --- | --- |
| `amount` | wymagane | Kwota do przeliczenia |
| `rate` | `23` | Całkowita stawka VAT: `23`, `8`, `5` albo `0` |
| `from_gross` | `false` | Odejmuje VAT od kwoty brutto zamiast go doliczać |
Odpowiedź zawiera `net`, `vat`, `gross` i całkowitą wartość `rate`.
```bash
curl -sS -X POST http://127.0.0.1:8660/v1/vat \
  -H 'Content-Type: application/json' \
  -d '{"amount":100}'
```
Odpowiedź: `{"net": "100.00", "vat": "23.00", "gross": "123.00", "rate": 23}`
## Błędy
Błędy mają postać `{"error": {"code": "...", "message": "..."}}`.
| Status | Kod | Znaczenie |
| --- | --- | --- |
| 400 | `bad_request` | Pusta lub niepoprawna treść JSON, liczba ze skrajnym wykładnikiem, na przykład `1e9999999999999999999`, treść niebędąca obiektem, niepoprawny `Content-Length` albo błąd walidacji żądania |
| 404 | `not_found` | Nieznany adres |
| 405 | `method_not_allowed` | Znany adres z niewłaściwą metodą; nagłówek `Allow` wskazuje wymaganą metodę |
| 413 | `too_large` | Zadeklarowana treść większa niż 65536 bajtów; treść nie jest odczytywana |
| 422 | `invalid_value` | Istniejący `ValueError` obliczeń; komunikat jest zwracany bez zmian |
