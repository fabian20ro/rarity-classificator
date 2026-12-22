# Sens, POS și contexte · 22 decembrie 2026

**Păstrăm scorurile.** Dintre cele 1.800 de forme expuse în
[simulare](../2026-12-22-spelling-fallback/README.md), doar 23 au un
sens candidat compatibil morfologic în două fragmente distincte de pe
gazde diferite. Niciuna nu are o confirmare semantică reutilizabilă în
cele cinci arhive de audit și predicții verificate. Nu estimăm acuratețea.

[O linie per formă](results/forms.csv) · [Totaluri](results/coverage.csv) ·
[Amprentele intrărilor](results/inputs.json)

| Forme | Grafie concurentă | Fallback 4 | Total |
|---|---:|---:|---:|
| Selectate, fără cele 200 protejate | 325 | 1.475 | 1.800 |
| Două gazde | 324 | 1.461 | 1.785 |
| Română și calitate pe ambele | 271 | 1.250 | 1.521 |
| Lemă exactă și același POS admis pe ambele, fără participiu la ocurența folosită | 48 | 783 | 831 |
| Cel puțin un sens strict în index, indiferent de context | 178 | 0 | 178 |
| Sens candidat comun după filtre | 23 | 0 | 23 |
| Indicii de omonimie sau paradigme concurente | 24 | 28 | 52 |
| Participiu pe cel puțin o gazdă | 7 | 161 | 168 |
| Participiu pe ambele | 2 | 80 | 82 |
| Aceeași altă lemă atestată cu POS-ul observat pe ambele | 49 | 7 | 56 |

Indicatorii se suprapun. 1.845 ID-uri în snapshotul local. 14 forme cu
grafie concurentă sunt la nivelul 1, în afara politicii aprobate pentru 2–5.
CoRoLa rămâne exclusiv pentru cercetare necomercială.

## Ce susțin datele

- 3.600 de perechi formă–document, 2.256 de documente FineWeb și 3.679
  de ocurențe. Două fragmente salvate per formă. Extragerile suplimentare
  pentru 50 și 412 nu adaugă nimic aici. Eliminăm prefixul www. Trei
  perechi au text identic după normalizarea spațiilor. Gazde diferite pot
  republica același material.
- langid pe fragment și fereastra locală, minimum cinci cuvinte și 30 de
  litere local, filtrele tehnice existente. spaCy ro_core_news_sm 3.7.0
  fără parser și NER, token exact la același offset. Potrivirile sunt
  indicii automate. O singură ocurență compatibilă per gazdă ajunge
  pentru two_direct. Nu restaurăm diacriticele.
- 318 fișiere sursă verificate prin SHA-256. Din 906 intrări de sens
  pentru grafia și POS-ul admise, 857 trec proiecția strictă cu verificarea
  părinților, genului nominal și tranzitivității. 144 de forme au mai multe
  sensuri. Intersectăm perechile POS–ID pe două gazde după restricțiile
  de număr și contradicțiile de gen observabile, inclusiv acordul neutrelor.
  Datele morfologice lipsă nu confirmă acordul. Nu deducem regimul verbal
  sau sensul din context. La 22 din 23 rămân mai mulți candidați.
  Numai „prospera” are unul singur, dar unul dintre fragmente conține
  construcția suspectă „se pot prospera”.

## Omonime și participii

46 de forme au mai multe înregistrări LOC după eliminarea accentului,
13 au mai multe antete distincte în arborii sursă verificați și opt au
mai multe POS-uri LOC — ferice, para, politica, ras, scăldat, stereotip,
subînțeles, urat. Uniunea de 52 este un semnal de risc. Paradigmele
multiple pot fi variante ale aceleiași leme. La „ferice” și „para” LOC
include suplimentar interjecția, absentă din snapshot. Verificăm domeniul
inventarului înainte de orice extindere.

La 50 de forme apar substantive articulate cu altă lemă admisă pe ambele
gazde. 48 au în LOC exclusiv verb pentru grafia țintă. De exemplu,
„urina” poate fi substantivul articulat de la „urină”. La „politica”,
analiza indică „politică”. Chiar și lema exactă poate înșela la „soc”
în texte fără diacritice.

Din cele 168 cu VerbForm=Part, LOC admite doar adjectiv la 131, doar
substantiv la 31, doar verb la trei și adjectiv plus substantiv la trei.
Dintre cele 82 cu participiu repetat, 75 repetă aceeași lemă și 72 au și
verb LOC pentru ea. La „urat”, spaCy dă „ura” atât în „e foarte urat”,
cât și în „le-a urat”. La „clorhidrat” propune „clorhidra”, fără verb
LOC. Izolăm ocurența suspectă. Nu excludem automat toată forma.

## Următorul experiment

Filtrul conservative_pool cere fallback, două gazde și texte distincte,
fără indicii de ambiguitate și cu toate ocurențele eligibile morfologic.
Rezultă 761 de forme fără sens strict — 536 substantive, 178 adjective,
47 verbe. 373 sunt menționate în alte definiții rebus. Mențiunile nu
definesc automat cuvântul.

**Prioritate pentru acoperirea lexicală.** La cheia fără diacritice lipsesc
757 de pagini din cache. Dintre cele patru prezente, „acetic” are antet
adjectival, „locațiune” și „nație” apar în antete comune cu variante,
iar „remis” trimite la „remite”. Folosim aceste patru cazuri ca teste
pentru extragerea strictă. Pentru celelalte căutăm întâi o sursă lexicală
cu drept de reutilizare și proveniență pe sens. Măsurăm câte forme câștigă
sens, POS și restricții verificabile, apoi repetăm intersecția pe cele
două documente. Fără recalibrare sau promovare pe baza frecvenței.

## Reproducere offline

Din proiect, archive indică directorul privat build/d1, cache indică
generator-rebus/.cache/dex_definitions. Folosiți mediile locale arhivate.
Textele, gazdele și occurrences.csv rămân în directorul temporar.

```sh
set -e
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
dir=docs/research/2026-12-22-context-1800
work=$(mktemp -d)
py="$archive/exact-form-code/.venv/bin/python"
"$py" "$dir/select_forms.py" "$archive" "$work"
"$archive/spacy-pos-env/bin/python" "$dir/observe.py" "$work" pos
"$archive/occurrence-language-env/bin/python" "$dir/observe.py" "$work" language
"$py" "$dir/report.py" "$archive" "$work" "$cache" "$work/results"
diff -qr "$dir/results" "$work/results"
```
