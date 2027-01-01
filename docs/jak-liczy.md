# Jak program liczy

Kwoty i stawki dla każdego roku są w folderze [taxcalc/data](../taxcalc/data), razem z linkami do źródeł. Poniżej jest kolejność obliczeń.

## Etat, zlecenie i dzieło: jeden miesiąc

```mermaid
flowchart TD
    A["Brutto"] --> B["Składki społeczne:<br/>emerytalna, rentowa, chorobowa"]
    B --> C["Przychód zwolniony:<br/>ulga dla młodych"]
    C --> D["Koszty uzyskania przychodu:<br/>autorskie 50% i zwykłe"]
    D --> E["Dochód, zaokrąglony do złotego"]
    E --> F["Zaliczka: 12% albo 32%<br/>minus kwota wolna z PIT-2"]
    B --> G["Składka zdrowotna 9%<br/>z możliwym obniżeniem"]
    F --> H["Na rękę"]
    G --> H
    B --> H
    P["Wpłata pracownika na PPK albo PPE"] --> H
```

Program liczy 12 miesięcy po kolei i pamięta sumy od początku roku, bo od nich zależą limity i próg 32%.

### 1. Składki społeczne

| Składka | Pracownik | Pracodawca |
| --- | --- | --- |
| Emerytalna | 9,76% | 9,76% |
| Rentowa | 1,5% | 6,5% |
| Chorobowa | 2,45% | brak |
| Wypadkowa | brak | 1,67% |
| Fundusz Pracy | brak | 2,45% |
| FGŚP | brak | 0,1% |

- Emerytalna i rentowa mają roczny limit podstawy: 260 190 zł w 2025, 282 600 zł w 2026 i 300 990 zł w 2027 roku.
- Funduszu Pracy nie ma, gdy brutto jest niższe od płacy minimalnej.
- Zlecenie ma wszystkie składki (`pelne`), tylko zdrowotną (`zdrowotne`) albo żadnych (`student`). Umowa o dzieło nie ma składek.

### 2. Ulga dla młodych

Zwalnia z podatku przychód do 85 528 zł rocznie. Składki płaci się normalnie. Gdy limit kończy się w środku miesiąca, koszty procentowe i składki odlicza się tylko od opodatkowanej części. Umowa o dzieło nie ma tej ulgi.

### 3. Koszty uzyskania przychodu

Podstawa kosztów procentowych to brutto minus składki społeczne.

- Koszty autorskie: 50% podstawy razy udział z opcji `--kup50`. Przy 100 to 50% podstawy, przy 50 to 25%.
- Pozostała część na etacie: 250 zł miesięcznie albo 300 zł z opcją `--dojazd`. Przy `--kup50 100` tych kosztów nie ma.
- Pozostała część na zleceniu i dziele: 20% podstawy.
- Koszty autorskie razem z przychodem z ulgi dla młodych mają limit 120 000 zł rocznie.

### 4. Zaliczka na podatek

- Etat: 12% do 120 000 zł dochodu od początku roku, a od nadwyżki 32%. Z opcją `--bez-32` cały rok 12%.
- Zlecenie i dzieło: zawsze 12%. Różnicę pokazuje rozliczenie roczne.
- Od zaliczki odejmuje się kwotę z PIT-2: 300, 150, 100 albo 0 zł.

### 5. Składka zdrowotna

To 9% z kwoty brutto pomniejszonej o składki społeczne. Nie może być wyższa niż zaliczka policzona według zasad z 31 grudnia 2021 roku, dlatego przy niskich wynagrodzeniach jest obniżana.

### 6. PPK i PPE

Wpłatę pracownika odejmuje się od kwoty na rękę. Wpłata pracodawcy jest opodatkowana, ale nie ma od niej składek.

| Plan | Pracownik | Pracodawca |
| --- | --- | --- |
| PPK | 0,5–4% | 1,5–4% |
| PPE | dowolnie | 0,1–7% |

## Od kwoty na rękę do brutto

Program sprawdza kolejne kwoty brutto, dzieląc zakres na pół, aż znajdzie taką, która daje co najmniej podaną kwotę na rękę, a grosz mniej już jej nie daje. Przy zmiennych kwotach robi to dla każdego miesiąca osobno.

## Rozliczenie roczne

Podatek od dochodu z całego roku to 12% do 120 000 zł i 32% od nadwyżki, minus 3600 zł. Program odejmuje od niego pobrane zaliczki. Wynik to dopłata albo zwrot.

## B2B

```mermaid
flowchart TD
    A["Przychód bez VAT"] --> B["Minus koszty firmy"]
    B --> C["Minus składki społeczne:<br/>pełne, preferencyjne albo brak"]
    C --> D["Dochód"]
    D --> E["Skala:<br/>zdrowotna 9%, podatek 12% i 32%"]
    D --> F["Liniowy:<br/>zdrowotna 4,9%, podatek 19%"]
    E --> G["Na rękę na skali"]
    F --> H["Na rękę na liniowym"]
```

- Składki społeczne liczy się od stałej podstawy, innej dla pełnego i preferencyjnego ZUS. Fundusz Pracy jest tylko przy pełnym.
- Składka zdrowotna ma miesięczne minimum, inne w styczniu i inne od lutego.
- Na skali podatek roczny jest pomniejszony o 3600 zł.
- Na liniowym zapłaconą składkę zdrowotną odlicza się od dochodu do limitu: 12 900 zł w 2025, 14 100 zł w 2026 i 15 100 zł w 2027 roku.

## VAT

- Od netto: VAT to netto razy stawka.
- Od brutto: VAT to brutto razy stawka, podzielone przez 100 plus stawka.

## Zaokrąglenia

Składki i koszty procentowe zaokrągla się do grosza, a dochód i podatek do pełnych złotych, zawsze połówki w górę.
