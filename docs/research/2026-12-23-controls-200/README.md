# Sensuri comune și erori de minimum două niveluri · 23 decembrie 2026

**Păstrăm scorurile.** Un candidat comun este compatibil gramatical în
două documente. Numărul de candidați depinde și de acoperirea dicționarului.
Nu identifică automat sensul din text.

[Forme](results/forms.csv) · [Proveniență](results/paths.csv) ·
[Controale](results/controls.csv) · [Grupuri](results/strata.csv) ·
[Simulări](results/effects.csv) · [Schimbări individuale](results/changes.csv)

## Acoperire și erori înainte de simulare

| Criteriu | Pilot 150 | Risc 50 |
|---|---:|---:|
| Definiție autonomă recuperată | 134 | 46 |
| Două documente arhivate | 117 | 38 |
| Erori ≥2 / forme cu un candidat comun | 0/11 | 3/9 |
| Erori ≥2 / forme cu mai mulți | 1/27 | 0/7 |
| Erori ≥2 / forme fără candidat comun | 8/112 | 4/34 |
| Sintagmă repetată, inclusă și la multiple | 0/1 | fără cazuri |

Aceleași 321 de fragmente și 335 de ocurențe. 11 forme au un singur document,
34 niciunul. Cele 200 rămân în numitor. Am repetat
[extragerea dexonline](../2026-12-23-recover-761/README.md) pe grafiile
protejate, incluzând toate modelele LOC compatibile cu POS-ul observat.
Fiecare ID comun cere aceeași cale lexicală, două gazde și texte distincte.
Selecția folosește exclusiv grafia, limba, calitatea tehnică și morfologia.
Verdictele contextuale și scorurile intervin după extragere.

Auditul anterior acceptase ambele fragmente pentru 10/11 forme cu un
candidat în pilot și 0/9 în lotul de risc. În cele nouă cazuri de risc,
patru au cel puțin o respingere, cinci rămân neclarificate. Pentru
candidați multipli, 11/27 și 2/7 au ambele fragmente acceptate.
În total 16/108 fragmente cu un candidat comun sau mai mulți au fost
respinse. Acceptarea fragmentului nu certifică ID-ul de sens nou.
Singura sintagmă repetată, „la rând”, are ambele fragmente neclarificate
în auditul vechi și scor automat 1. Nu putem estima efectul sintagmelor.

## Efect simulat

Comparație retrospectivă cu final_oof din
[auditul anterior](../2026-12-22-final-audit/README.md), înainte de
suprascrierile umane. Simulăm 4→3 numai fără wordfreq, alternativ pentru
fiecare tip de dovadă comună. Acesta este un test exploratoriu mai larg
decât filtrul celor 761. Nu am ajustat praguri pe aceste rezultate.

| Regulă | Schimbări 150 / 50 | Erori ≥2 pe 150 / 50 | Evitate / introduse în total |
|---|---:|---:|---:|
| Politica actuală | 0 / 0 | 9 / 7 | 0 / 0 |
| Unic | 1 / 7 | 9 / 5 | 3 / 1 |
| Multiplu | 1 / 3 | 9 / 7 | 0 / 0 |
| Sintagmă | 0 / 0 | 9 / 7 | 0 / 0 |
| Oricare | 2 / 10 | 9 / 5 | 3 / 1 |
| Filtrul anterior FineWeb + CoRoLa | 0 / 3 | 9 / 5 | 2 / 0 |
| Filtrul anterior și dovadă comună obligatorie | 0 / 1 | 9 / 6 | 1 / 0 |

- Unic apropie „utilizabil”, „împrejurare” și „învinețire” de 2.
  „Descojit”, evaluat cu 5, devine eroare mare. Auditul semnalase deja
  participiul verbal. „Glandular” pierde acordul exact în pilot.
- Multiplu apropie „praștie” și „tifos”, dar pierde acordul exact
  pentru „adăpătoare” și „instrumentație”. Efect net nul asupra erorilor mari.
- Oricare schimbă 12 forme, șapte mai aproape și cinci mai departe.
  Patru acorduri exacte câștigate și patru pierdute. Cu final_frozen,
  erorile trec de la 8/7 la 8/5. Lotul de risc a fost selectat pentru
  dezacorduri. Nu extrapolăm rata la inventar.
- Pe ruta anterioară, cerința de sens comun păstrează doar „împrejurare”.
  Pierde corecția mare „ghemuit” și acordul exact „muls”. Cu modificările
  de grafie păstrate identic, totalul anterior 7/5 devine 7/6.
  CoRoLa rămâne pentru cercetare necomercială.

**Urmează** diagnostic offline pe formele modificate. Separăm erorile
de POS și participiile de calitatea textului. Verificăm dacă o regulă
observabilă fără etichetele de audit elimină eroarea „descojit” și ce
corecții utile pierde. Fără promovare din simpla unicitate.

## Reproducere offline

Din proiect, archive indică directorul privat build/d1. Reutilizăm arhiva
și mediile din auditul celor 761. CSV-urile cu texte rămân locale.

```sh
set -e
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
c=docs/research/2026-12-23-controls-200
b=docs/research/2026-12-23-recover-761
o=docs/research/2026-12-22-context-1800
z=$(mktemp -d)
py="$archive/exact-form-code/.venv/bin/python"
ln -s "$archive/recover-761-2026-12-23/dex.sql.gz" "$z/dex.sql.gz"
"$py" "$c/prepare.py" "$archive" "$z"
"$archive/spacy-pos-env/bin/python" "$o/observe.py" "$z" pos
"$archive/occurrence-language-env/bin/python" "$o/observe.py" "$z" language
"$py" "$c/bind.py" "$z"
for part in extract trees phrases
do
  "$py" "$b/$part.py" "$z" --controls
done
"$py" "$b/audit.py" "$z" "$z" "$z/results" --controls
"$py" "$c/compare.py" "$archive" "$z" "$z/results"
"$py" "$c/check.py" "$z/results"
diff -qr "$c/results" "$z/results"
```
