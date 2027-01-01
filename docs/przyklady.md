# Przykłady z wynikami

Wszystkie wyniki pochodzą z programu. Przykłady podają rok 2026; bez `--rok` program bierze najnowszy.

## Etat: 15 000 zł brutto, miesiąc po miesiącu

W październiku dochód przekracza 120 000 zł i zaczyna się stawka 32%.

```
python3 -m taxcalc etat 15000 --rok 2026 --miesiace
```

```
Umowa: etat, rok 2026

Styczeń
  Brutto                                       15000,00 zł
  Składka emerytalna                            1464,00 zł
  Składka rentowa                                225,00 zł
  Składka chorobowa                              367,50 zł
  Składka zdrowotna                             1164,92 zł
  Pozostałe koszty uzyskania przychodu           250,00 zł
  Zaliczka na podatek                           1223,00 zł
  NA RĘKĘ                                      10555,58 zł
  Koszt pracodawcy                             18072,00 zł

  Miesiąc               Brutto         Podatek         Na rękę
  styczeń          15000,00 zł      1223,00 zł     10555,58 zł
  luty             15000,00 zł      1223,00 zł     10555,58 zł
  marzec           15000,00 zł      1223,00 zł     10555,58 zł
  kwiecień         15000,00 zł      1223,00 zł     10555,58 zł
  maj              15000,00 zł      1223,00 zł     10555,58 zł
  czerwiec         15000,00 zł      1223,00 zł     10555,58 zł
  lipiec           15000,00 zł      1223,00 zł     10555,58 zł
  sierpień         15000,00 zł      1223,00 zł     10555,58 zł
  wrzesień         15000,00 zł      1223,00 zł     10555,58 zł
  październik      15000,00 zł      2610,00 zł      9168,58 zł
  listopad         15000,00 zł      3762,00 zł      8016,58 zł
  grudzień         15000,00 zł      3762,00 zł      8016,58 zł

Cały rok
  Brutto                                      180000,00 zł
  Składka emerytalna                           17568,00 zł
  Składka rentowa                               2700,00 zł
  Składka chorobowa                             4410,00 zł
  Składka zdrowotna                            13979,04 zł
  Pozostałe koszty uzyskania przychodu          3000,00 zł
  Zaliczka na podatek                          21141,00 zł
  NA RĘKĘ                                     120201,96 zł
  Koszt pracodawcy                            216864,00 zł

Rozliczenie roczne (bez małżonka i innych ulg)
  Podatek należny                              21143,00 zł
  Dopłata podatku                                  2,00 zł
```

## Etat: ile brutto, żeby dostać 6000 zł

```
python3 -m taxcalc etat 6000 --od-netto --rok 2026
```

```
Umowa: etat, rok 2026

Styczeń
  Brutto                                        8317,21 zł
  Składka emerytalna                             811,76 zł
  Składka rentowa                                124,76 zł
  Składka chorobowa                              203,77 zł
  Składka zdrowotna                              645,92 zł
  Pozostałe koszty uzyskania przychodu           250,00 zł
  Zaliczka na podatek                            531,00 zł
  NA RĘKĘ                                       6000,00 zł
  Koszt pracodawcy                             10020,58 zł

Cały rok
  Brutto                                       99806,52 zł
  Składka emerytalna                            9741,12 zł
  Składka rentowa                               1497,12 zł
  Składka chorobowa                             2445,24 zł
  Składka zdrowotna                             7751,04 zł
  Pozostałe koszty uzyskania przychodu          3000,00 zł
  Zaliczka na podatek                           6372,00 zł
  NA RĘKĘ                                      72000,00 zł
  Koszt pracodawcy                            120246,96 zł

Rozliczenie roczne (bez małżonka i innych ulg)
  Podatek należny                               6375,00 zł
  Dopłata podatku                                  3,00 zł
```

## Etat z kosztami autorskimi 50% od połowy pensji

```
python3 -m taxcalc etat 8000 --kup50 50 --rok 2026
```

```
Umowa: etat, rok 2026

Styczeń
  Brutto                                        8000,00 zł
  Składka emerytalna                             780,80 zł
  Składka rentowa                                120,00 zł
  Składka chorobowa                              196,00 zł
  Składka zdrowotna                              621,29 zł
  Koszty autorskie 50%                          1725,80 zł
  Pozostałe koszty uzyskania przychodu           250,00 zł
  Zaliczka na podatek                            291,00 zł
  NA RĘKĘ                                       5990,91 zł
  Koszt pracodawcy                              9638,40 zł

Cały rok
  Brutto                                       96000,00 zł
  Składka emerytalna                            9369,60 zł
  Składka rentowa                               1440,00 zł
  Składka chorobowa                             2352,00 zł
  Składka zdrowotna                             7455,48 zł
  Koszty autorskie 50%                         20709,60 zł
  Pozostałe koszty uzyskania przychodu          3000,00 zł
  Zaliczka na podatek                           3492,00 zł
  NA RĘKĘ                                      71890,92 zł
  Koszt pracodawcy                            115660,80 zł

Rozliczenie roczne (bez małżonka i innych ulg)
  Podatek należny                               3495,00 zł
  Dopłata podatku                                  3,00 zł
```

## Zmienne wynagrodzenie i jeden miesiąc bez pracy

Podajesz 12 kwot, od stycznia do grudnia.

```
python3 -m taxcalc etat 0 8000 8000 8000 8000 8000 8000 8000 8000 8000 8000 30000 --rok 2026
```

```
Umowa: etat, rok 2026

  Miesiąc               Brutto         Podatek         Na rękę
  styczeń              0,00 zł         0,00 zł         0,00 zł
  luty              8000,00 zł       498,00 zł      5783,91 zł
  marzec            8000,00 zł       498,00 zł      5783,91 zł
  kwiecień          8000,00 zł       498,00 zł      5783,91 zł
  maj               8000,00 zł       498,00 zł      5783,91 zł
  czerwiec          8000,00 zł       498,00 zł      5783,91 zł
  lipiec            8000,00 zł       498,00 zł      5783,91 zł
  sierpień          8000,00 zł       498,00 zł      5783,91 zł
  wrzesień          8000,00 zł       498,00 zł      5783,91 zł
  październik       8000,00 zł       498,00 zł      5783,91 zł
  listopad          8000,00 zł       498,00 zł      5783,91 zł
  grudzień         30000,00 zł      2776,00 zł     20781,17 zł

Cały rok
  Brutto                                      110000,00 zł
  Składka emerytalna                           10736,00 zł
  Składka rentowa                               1650,00 zł
  Składka chorobowa                             2695,00 zł
  Składka zdrowotna                             8542,73 zł
  Pozostałe koszty uzyskania przychodu          2750,00 zł
  Zaliczka na podatek                           7756,00 zł
  NA RĘKĘ                                      78620,27 zł
  Koszt pracodawcy                            132528,00 zł

Rozliczenie roczne (bez małżonka i innych ulg)
  Podatek należny                               7460,00 zł
  Zwrot podatku                                  296,00 zł
```

## Etat do 26 lat z PPK

Ulga kończy się po przekroczeniu 85 528 zł przychodu.

```
python3 -m taxcalc etat 8000 --mlody --ppk 2 1,5 --rok 2026
```

```
Umowa: etat, rok 2026

Styczeń
  Brutto                                        8000,00 zł
  Składka emerytalna                             780,80 zł
  Składka rentowa                                120,00 zł
  Składka chorobowa                              196,00 zł
  Składka zdrowotna                              621,29 zł
  Wpłata pracownika na PPK                       160,00 zł
  Wpłata pracodawcy na PPK                       120,00 zł
  Zwolnione z podatku (ulga dla młodych)        8120,00 zł
  Zaliczka na podatek                              0,00 zł
  NA RĘKĘ                                       6121,91 zł
  Koszt pracodawcy                              9758,40 zł

Cały rok
  Brutto                                       96000,00 zł
  Składka emerytalna                            9369,60 zł
  Składka rentowa                               1440,00 zł
  Składka chorobowa                             2352,00 zł
  Składka zdrowotna                             7455,48 zł
  Wpłata pracownika na PPK                      1920,00 zł
  Wpłata pracodawcy na PPK                      1440,00 zł
  Zwolnione z podatku (ulga dla młodych)       85528,00 zł
  Pozostałe koszty uzyskania przychodu           500,00 zł
  Zaliczka na podatek                            577,00 zł
  NA RĘKĘ                                      72885,92 zł
  Koszt pracodawcy                            117100,80 zł

Rozliczenie roczne (bez małżonka i innych ulg)
  Podatek należny                                  0,00 zł
  Zwrot podatku                                  577,00 zł
```

## Zlecenie: student do 26 lat

```
python3 -m taxcalc zlecenie 5000 --ubezpieczenie student --mlody --rok 2026
```

```
Umowa: zlecenie, rok 2026

Styczeń
  Brutto                                        5000,00 zł
  Zwolnione z podatku (ulga dla młodych)        5000,00 zł
  Zaliczka na podatek                              0,00 zł
  NA RĘKĘ                                       5000,00 zł
  Koszt pracodawcy                              5000,00 zł

Cały rok
  Brutto                                       60000,00 zł
  Zwolnione z podatku (ulga dla młodych)       60000,00 zł
  Zaliczka na podatek                              0,00 zł
  NA RĘKĘ                                      60000,00 zł
  Koszt pracodawcy                             60000,00 zł

Rozliczenie roczne (bez małżonka i innych ulg)
  Podatek należny                                  0,00 zł
  Dopłata podatku                                  0,00 zł
```

## Umowa o dzieło

```
python3 -m taxcalc dzielo 5000 --rok 2026
```

```
Umowa: dzieło, rok 2026

Styczeń
  Brutto                                        5000,00 zł
  Pozostałe koszty uzyskania przychodu          1000,00 zł
  Zaliczka na podatek                            180,00 zł
  NA RĘKĘ                                       4820,00 zł
  Koszt pracodawcy                              5000,00 zł

Cały rok
  Brutto                                       60000,00 zł
  Pozostałe koszty uzyskania przychodu         12000,00 zł
  Zaliczka na podatek                           2160,00 zł
  NA RĘKĘ                                      57840,00 zł
  Koszt pracodawcy                             60000,00 zł

Rozliczenie roczne (bez małżonka i innych ulg)
  Podatek należny                               2160,00 zł
  Dopłata podatku                                  0,00 zł
```

## B2B: 15 000 zł przychodu i 1000 zł kosztów

```
python3 -m taxcalc b2b 15000 --koszty 1000 --rok 2026
```

```
B2B, rok 2026, ZUS: pelny

Cały rok                            Skala 12/32%       Liniowy 19%
  Przychód bez VAT                  180000,00 zł      180000,00 zł
  Koszty firmy                       12000,00 zł       12000,00 zł
  Składki społeczne                  23121,12 zł       23121,12 zł
  Składka zdrowotna                  13039,08 zł        7099,08 zł
  Podatek                            18761,00 zł       26178,00 zł
  NA RĘKĘ                           113078,80 zł      111601,80 zł

Średnio w miesiącu                  Skala 12/32%       Liniowy 19%
  Przychód bez VAT                   15000,00 zł       15000,00 zł
  Koszty firmy                        1000,00 zł        1000,00 zł
  Składki społeczne                   1926,76 zł        1926,76 zł
  Składka zdrowotna                   1086,59 zł         591,59 zł
  Podatek                             1563,42 zł        2181,50 zł
  NA RĘKĘ                             9423,23 zł        9300,15 zł
```

## VAT od kwoty brutto

```
python3 -m taxcalc vat 123 --od-brutto
```

```
  Netto                                          100,00 zł
  VAT 23%                                         23,00 zł
  Brutto                                         123,00 zł
```
