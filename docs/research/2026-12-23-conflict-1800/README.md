# Conflictele explicite de acord pe 1.800 de forme

Păstrăm scorurile. Măsurăm pierderea unei dovezi automate din două
documente. Fără verdict semantic pentru aceste perechi, nu știm câte
erori evităm sau câte confirmări corecte pierdem.

| POS din inventar | Forme | Bază lexicală înainte → după | Pierdute | Bază prose înainte → după | Pierdute |
|---|---:|---:|---:|---:|---:|
| Adjectiv | 504 | 175 → 165 | 10 | 111 → 105 | 6 |
| Substantiv | 930 | 515 → 510 | 5 | 362 → 357 | 5 |
| Verb | 358 | 65 → 65 | 0 | 41 → 41 | 0 |
| Mai multe POS | 8 | 0 → 0 | 0 | 0 → 0 | 0 |
| Total | 1.800 | 755 → 740 | 15 (1,99%) | 514 → 503 | 11 (2,14%) |

91 de forme au cel puțin un conflict în analiza automată a tuturor
ocurențelor. Doar 15 pierd ultimul candidat comun. Toate 15 provin din
lotul de 761 cu definiții recuperate. Fără sintagme, bilanțul rămâne
identic ca pierderi (752 → 737 și 511 → 500). Verbele nu au test propriu
de acord în această regulă. Un conflict la alt POS observat pe grafia
unui verb nu invalidează o utilizare verbală eligibilă.

- Pierderi pe ambele baze — axiologic, inelar, intramuscular, microscopic,
  nefondat, referențial, frotiu, pecete, satisfacere, încrucișare, întemeietor.
- Numai pe baza lexicală — convex, preexistent, prospectiv, semestrial.
  Aceste forme nu treceau deja de baza prose.

## Participii

- 168 de forme cu participiu observat de spaCy în cel puțin un context
  de calitate în română. Niciuna cu două documente eligibile inițial.
  Efectul suplimentar al filtrului nu poate fi estimat aici.
- 151 de grafii posibile de participiu în arhiva dexonline (flexiuni
  52/106 pentru V/VT), dintre care 123 și în grupul anterior. Dintre
  cele 151, rămân 9/9 adjective și 1/1 substantive cu dovadă lexicală,
  respectiv 3/3 adjective după prose. Toate pierderile sunt în afara
  ambelor grupuri. Posibilitatea lexicală nu stabilește utilizarea.

## Metodă

3.679 de ocurențe în 3.600 de perechi formă–document. Refolosim
[selecția](../2026-12-22-context-1800/README.md) și cele 23 de forme cu
POS și ID comun, plus [729 cu sens autonom și trei numai cu sintagmă](../2026-12-23-recover-761/README.md).
Cerem două gazde și texte distincte. Pentru recuperări păstrăm aceeași
cale lexicală (rând în paths.csv și ID de sens), verificată la fiecare
offset. Un alt exemplu eligibil în același document poate păstra dovada.

Pe a doua bază aplicăm înainte de comparație și filtrele de grafie,
proză, auxiliar și supin din [experimentul pe 321 de fragmente](../2026-12-23-syntax-321/README.md).
În fiecare comparație schimbăm exclusiv excluderea ocurențelor cu
valori explicite incompatibile de gen sau număr între adjectiv și
regent/subiect ori între substantiv și determinant. Păstrăm acordul
necunoscut și coordonările. spaCy ro_core_news_sm 3.7.0 cu parser,
verificare față de POS, lemă și morfologie arhivate. Etichetarea și
atașarea sintactică pot fi greșite. La „pecete”, de exemplu, parserul
semnalează conflict de număr atât cu „o”, cât și cu „această”.

[Totaluri și intersecții POS × participiu](results/summary.csv) ·
[Forme](results/forms.csv) · [Ocurențe](results/occurrences.csv) ·
[Legături verbale](results/participles.csv)

## Reproducere offline

Din proiect, archive indică directorul privat build/d1 cu arhiva
dexonline existentă. Citim fișierul comprimat fără execuție SQL.

```sh
set -e
base=docs/research/2026-12-23
n=$base-conflict-1800
dest=$(mktemp -d)
export PYTHONPATH=src:$base-agreement:$base-fineweb-five:$base-recover-761
"$archive/exact-form-code/.venv/bin/python" "$base-corpus-lexical/participles.py" "$archive/recover-761-2026-12-23" --inventory "$dest"
"$archive/spacy-pos-env/bin/python" "$n/run.py" "$archive/context-1800-2026-12-22" "$dest"
diff -qr "$n/results" "$dest"
```
