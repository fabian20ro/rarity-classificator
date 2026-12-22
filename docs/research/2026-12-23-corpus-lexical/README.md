# Corpusuri și sensuri comune · 23 decembrie 2026

**Păstrăm scorurile.** Comparație retrospectivă pe aceleași controale.
Cazul „descojit” era cunoscut înainte de alegerea filtrului. Rezultatele
măsoară sensibilitatea pe acest lot, fără validare independentă.

[Metrici](results/effects.csv) · [Schimbări](results/changes.csv) ·
[Forme](results/focus.csv) · [Ocurențe](results/occurrences.csv) ·
[Sensibilitate](results/sensitivity.csv) · [Surse](results/inputs.json)

## Simulare

Punct de plecare final_oof, înaintea suprascrierilor umane. Simulăm numai
4→3 fără wordfreq. Grafiile concurente rămân neschimbate. Ruta de
[corpus](../2026-12-22-spelling-fallback/README.md) păstrează filtrul
anterior pe fallback fără sens eligibil în vechiul index, fără concurent,
minimum cinci gazde FineWeb și o ocurență la milion în CoRoLa. CoRoLa
rămâne pentru cercetare necomercială. Ruta
[lexicală](../2026-12-23-controls-200/README.md) cere un candidat comun
sau aceeași sintagmă pe două gazde. Nicio sintagmă nu schimbă scorul aici.

| Regula | Schimbări 150 / 50 | Erori ≥2 pe 150 / 50 | Evitate / introduse |
|---|---:|---:|---:|
| Actuală | 0 / 0 | 9 / 7 | 0 / 0 |
| Corpus | 0 / 3 | 9 / 5 | 2 / 0 |
| Lexicală | 2 / 10 | 9 / 5 | 3 / 1 |
| Ambele obligatorii | 0 / 1 | 9 / 6 | 1 / 0 |
| Oricare | 2 / 12 | 9 / 4 | 4 / 1 |
| Oricare, excludere globală a participiilor | 2 / 9 | 9 / 4 | 3 / 0 |
| Oricare, doar calitate tehnică | 2 / 11 | 9 / 4 | 4 / 1 |
| Oricare, filtru verbal pe ocurență | 2 / 11 | 9 / 3 | 4 / 0 |
| Oricare, ambele filtre | 2 / 10 | 9 / 3 | 4 / 0 |
| Corpus sau candidat unic cu ambele filtre | 1 / 8 | 9 / 3 | 4 / 0 |
| Corpus sau lexical cu filtre și suport suplimentar | 1 / 8 | 9 / 4 | 3 / 0 |

Suportul suplimentar reutilizează cinci gazde și 0,1 la milion, fără
concurent. Pierde „învinețire” cu trei gazde. Cu final_frozen și ambele
filtre pe reuniune obținem 8/150 și 3/50 față de 8/150 și 7/50.
Verificările tehnice cer română la ambele niveluri și nicio alertă la
niciuna dintre ocurențele din cele două documente. Filtrul verbal oprește
schimbarea la VerbForm=Part sau la participiu dexonline (52/106) precedat
imediat de auxiliarul din tiparul testat. Acceptă și cratime Unicode.
Tiparul este incomplet și poate confunda auxiliarele cu verbe autonome.

## Cele 12 schimbări lexicale

Din 24 de fragmente, auditul salvat acceptase patru, respinsese patru și
lăsase 16 neclarificate. Există 25 de ocurențe. Numai „descojit” apare și
ca participiu în arhivă. Ambele ocurențe au ADJ la spaCy. „Le‑a descojit”
declanșează filtrul, „usturoi descojit” nu îl declanșează.

| Formă | Audit anterior | Efect 4→3 cu ambele filtre pe reuniune |
|---|---|---|
| glandular | ambele acceptate | pierde exactul pe pilot |
| instrumentație | ambele acceptate, tehnic și muzical | pierde exactul pe pilot |
| adăpătoare | una respinsă, una neclară | blocată de o fereastră prea scurtă |
| descojit | una respinsă, una neclară | blocată, evită eroarea față de 5 |
| fizioterapie | ambele neclare | pierde exactul |
| praștie | ambele neclare | devine exact |
| tifos | ambele neclare | devine exact |
| utilizabil | una respinsă, una neclară | elimină eroarea mare |
| împovăra | ambele neclare | devine exact |
| împrejurare | ambele neclare | elimină eroarea mare, ambele rute |
| învinețire | una respinsă, una neclară | elimină eroarea mare |
| înșurubare | ambele neclare | devine exact |

Corpusurile adaugă „ghemuit” și „muls”. Ambele sunt și participii, fără
indiciul verbal local. Eliminarea globală pierde o corecție mare și un
acord exact. Toate cele patru fragmente pentru aceste două forme fuseseră
respinse. Frecvențele agregate rămân distincte de cele două extrase.

## Robustețe și decizie

Verdictele vechi intră doar în diagnosticul ulterior. Dacă anulăm schimbările
cu cel puțin un fragment respins, rămân 9/150 și 6/50. Doar „împrejurare”
mai evită o eroare mare. Dacă cerem două acceptări anterioare, rămân 9/150
și 7/50. Multe verdicte neclare preced recuperarea definițiilor.

Recomandăm căutarea offline de documente suplimentare deja arhivate pentru
„ghemuit”, „muls”, „utilizabil” și „învinețire”, păstrând „descojit” drept
control negativ. Măsurăm întâi acoperirea pe gazde noi cu grafie, lemă și
POS compatibile. Nicio promovare automată pe baza acestui lot.

## Reproducere

Din proiect, cu archive drept cale absolută la arhiva privată build/d1.
Sunt necesare fișierele extragerii anterioare și copia locală dex.sql.gz.

```sh
set -e
h=docs/research/2026-12-23-corpus-lexical
b=docs/research/2026-12-23-recover-761
z="$archive/recover-200-2026-12-23"
py="$archive/exact-form-code/.venv/bin/python"
dest=$(mktemp -d)
PYTHONPATH=src:$b "$py" "$h/participles.py" "$z" --controls
"$py" "$h/check.py" "$archive" "$z" "$dest"
diff -qr "$h/results" "$dest"
```
