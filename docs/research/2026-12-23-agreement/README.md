# Acord, utilizări nominale și enumerări · 23 decembrie 2026

**Păstrăm scorurile.** Dintre cele patru propuneri, doar „utilizabil”
păstrează același sens candidat pe două gazde noi cu dovezi sintactice
explicite. Un acord formal poate apărea și în texte incoerente.

[Gazde și ID-uri](results/coverage.csv) · [Ocurențe](results/occurrences.csv) ·
[Simulări](results/effects.csv)

## Metodă

Am reanalizat 315 ocurențe din 307 perechi formă–document ale
[extragerii FineWeb](../2026-12-23-fineweb-five/README.md) cu parserul local
spaCy ro_core_news_sm 3.7.0. Verificăm poziția, POS-ul, lema și morfologia
față de fișierul anterior. Aplicăm filtrele înaintea comparației cu scorurile.
În new_hosts_only eliminăm toate gazdele primei selecții și cele anterioare.

1. Prose reproduce exact acoperirea după filtrele anterioare de text,
   limbă, POS, participiu și supin.
2. Screen elimină contradicțiile de gen sau număr și enumerările probabile
   (țintă între virgule ori conjunct după virgulă).
3. Uncoordinated exclude suplimentar coordonările, inclusiv alternativele
   cu „sau” și „ori”. Este un test de sensibilitate restrictiv.
4. Positive cere în plus acord explicit adjectiv–substantiv la atribut
   sau cu subiectul în construcții copulative. Pentru substantive cerem
   o funcție nominală identificabilă și absența unui conflict cu determinantul.
   Marcajul verbal_noun indică o analiză nominală a unei forme omografe
   cu un participiu. Nu demonstrează sensul de acțiune.

## Rezultate pe gazde noi

| Formă | Prose | Screen | Fără coordonări | Positive | ID comun după Positive |
|---|---:|---:|---:|---:|---|
| ghemuit | 9 | 7 | 7 | 2 | niciunul |
| muls | 2 | 1 | 1 | 1 | niciunul |
| utilizabil | 11 | 8 | 8 | 5 | 171518 |
| învinețire | 2 | 2 | 0 | 0 | niciunul |
| descojit | 0 | 0 | 0 | 0 | control fără date noi |

„Ghemuit” are trei interpretări nominale inițiale, două cu determinant
incompatibil. În etapa finală rămân un substantiv și un adjectiv, fără
ID comun. La „muls” se pierde enumerarea. Rămâne „laptele matern muls”.
În primul eșantion chiar „vinul muls” trece acordul, ceea ce arată limita
filtrului. La „învinețire” cele două coordonări pot fi utilizări valide.
La „utilizabil” trei conflicte aparente includ o posibilă eroare de
analiză a substantivului „site”. Pragul pozitiv poate pierde și exemple
corecte când parserul nu identifică termenul regent.

| Scenariu | Erori ≥2 pe 150 / 50 | Acorduri exacte pe 150 / 50 |
|---|---:|---:|
| Politica actuală | 9 / 7 | 90 / 16 |
| Prose | 9 / 3 | 88 / 20 |
| Screen | 9 / 3 | 88 / 19 |
| Fără coordonări | 9 / 4 | 88 / 19 |
| Positive | 9 / 5 | 88 / 19 |

Păstrăm fixe celelalte propuneri 4→3. Din cele două erori mari evitate
la Positive, doar „utilizabil” aparține celor patru forme reverificate.
„Împrejurare” este menținută din simularea precedentă. Blocarea lui
„descojit” rămâne fixă. Cu ambele eșantioane reunite Positive dă 9/4.
Final_frozen dă 8/5 pe gazde noi. Aceste comparații retrospective nu
validează generalizarea. Nicio etichetă nouă.

Recomandăm verificarea pe contextele deja auditate din cele 200 de
controale. Măsurăm separat fragmentele respinse eliminate și cele eligibile
pierdute, cu coordonările păstrate versus eliminate. Separăm neclaritățile.

## Reproducere offline

Din proiect, archive indică directorul privat build/d1.

```sh
set -e
a=docs/research/2026-12-23-agreement
dest=$(mktemp -d)
"$archive/spacy-pos-env/bin/python" "$a/analyze.py" "$archive/fineweb-five-2026-12-23" "$dest"
diff -qr "$a/results" "$dest"
"$archive/exact-form-code/.venv/bin/python" -m pytest -q "$a/test_syntax.py"
```
