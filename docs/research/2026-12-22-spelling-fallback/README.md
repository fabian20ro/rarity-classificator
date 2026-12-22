# Grafii concurente și sensuri lipsă · 22 decembrie 2026

**Decizie — păstrăm scorurile.** Diagnostic retrospectiv, după examinarea
erorilor. Nu este validare independentă. Fără evaluări noi, acces la DB sau
inferență. [Forme](results/exposed.csv) · [Metrici](results/metrics.csv) ·
[Impact pe inventar](results/coverage.csv) · [Surse locale](results/inputs.json).

Punct de plecare — [auditul automat](../2026-12-22-final-audit/README.md)
înainte de suprascrierile umane. Am inclus toate formele expuse, indiferent
de eroare. În CSV, base reprezintă final_oof, frozen reprezintă final_frozen.
A doua variantă folosește praguri ajustate pe pilot. Lotul de 50 a fost
selectat pentru risc. Nicio estimare de acuratețe pe populație.

## Grafii cu frecvență și concurenți

15 pe pilot, una pe lotul de risc. Un concurent adaugă diacritice fără
alte modificări și apare în inventar sau în lexiconul wordfreq 3.1.1 RO.
Simulăm +1 până la 4. Nu transferăm sensuri între grafii.

| Condiție | Schimbări pe 200 | ≥2 evitate / noi | Acorduri exacte pierdute / câștigate | Alte forme expuse |
|---|---:|---:|---:|---:|
| Orice concurent | 16 | 2 / 2 | 9 / 1 | 690 |
| Concurent mai frecvent în wordfreq | 7 | 2 / 0 | 2 / 1 | 325 |
| Aceeași condiție și FineWeb ≥2× CoRoLa | 6 | 2 / 0 | 2 / 0 | 176 |
| FineWeb ≥10× CoRoLa | 3 | 1 / 0 | 0 / 0 | 61 |

Raportul folosește frecvențe per milion, cu observații FineWeb pozitive.
Pentru ata, in, otel și tara, ambele fragmente auditate anterior reflectă
grafii fără diacritice. Ele nu măsoară contaminarea întregului corpus.
Pentru as, ambele sunt respinse, deși scorul 1 era corect.
Semnalul de frecvență mai mare rezolvă ata și in. Otel și tara se apropie
cu un nivel și rămân la distanță 2. Roman ajunge la scorul corect, iar
as și masa pierd acordul exact. Ambele erori evitate sunt pe pilot.

## Fără frecvență și fără sens eligibil

8 pe pilot și 26 pe lotul de risc. Indexul strict nu oferă sensuri pentru
aceste forme. Arhiva lexicală mai veche conține indicii pentru șase
(antereu, cioareci, micșurat, păpușire, sezisa și văietare), toate pe pilot.
Necesită verificarea relației lexicale, POS și restricțiilor înainte de
reutilizare. Niciuna nu rezolvă cele patru erori grave din acest grup.
Pentru ghemuit, utilizabil, împrejurare și învinețire lipsesc și sensurile
din arhiva veche. Toate sunt evaluate cu 2 și prezise cu 4.

Simulăm 4→3 numai fără grafii concurente și pe minimum cinci gazde FineWeb.
Toate modificările acestui grup apar pe lotul de 50.

| Condiție suplimentară | Schimbări | ≥2 evitate / noi | Alte forme expuse |
|---|---:|---:|---:|
| Niciuna | 11 | 3 / 1 | 8.169 |
| CoRoLa ≥0,1 per milion | 11 | 3 / 1 | 7.208 |
| Cel puțin o altă definiție rebus | 10 | 3 / 1 | 3.465 |
| Ambele condiții precedente | 10 | 3 / 1 | 3.314 |
| CoRoLa ≥1 per milion | 3 | 2 / 0 | 1.475 |

Pustnici este verb în inventar. Frecvența poate reflecta pluralul
substantivului. Regulile largi îl mută la 3 față de referința 5.
Pragul de 1 per milion mută ghemuit, împrejurare și muls. Primele două
intră în toleranță, ultimul devine exact. Utilizabil rămâne sub prag,
învinețire are trei gazde.

## Combinații exploratorii

| Reguli | ≥2 pe 150 | ≥2 pe 50 | Exact pe 200 | ±1 |
|---|---:|---:|---:|---:|
| Politica actuală | 9 | 7 | 106 | 92% |
| Concurent mai frecvent + prag CoRoLa 1 | 7 | 5 | 106 | 94% |
| FineWeb ≥10× CoRoLa + prag CoRoLa 1 | 8 | 5 | 107 | 93,5% |

Cele două grupuri sunt disjuncte. Prima combinație ar atinge 1.800 de
forme neevaluate (1.845 ID-uri), fără a include cele 200 protejate.
În varianta frozen scade de la 15 la 11 erori. Nu apar câștiguri directe
4↔5. Doar 10 observații schimbate, inclusiv trei la pragul CoRoLa.
CoRoLa rămâne limitată la cercetarea necomercială.

**Urmează** audit offline de acoperire pentru cele 1.800. Prioritate
pentru POS concurente, substantive articulate și participii. Măsurăm câte
au deja două contexte din surse distincte, cu sens și POS compatibile.
Nu promovăm automat scoruri din frecvențe agregate.

## Reproducere

Din proiect, cu arhiva privată în variabila archive. Snapshotul de după
aplicare servește exclusiv numărării impactului pe formele neevaluate.

```sh
dir=docs/research/2026-12-22-spelling-fallback
dest=$(mktemp -d)/results
PYTHONPATH=src python "$dir/audit.py" "$archive" "$dest"
diff -qr "$dir/results" "$dest"
```
