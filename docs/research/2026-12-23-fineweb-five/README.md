# FineWeb2 · cinci forme · 23 decembrie 2026

**Cele patru propuneri trec testul morfologic pe gazde noi.** Nu avem
replicare pentru controlul negativ. Păstrăm scorurile.

[Transfer](results/transfer.csv) · [Acoperire](results/coverage.csv) ·
[Ocurențe](results/occurrences.csv) · [Efect asupra erorilor](results/effects.csv)

## Buget și eșantion

Două extrageri secvențiale la revizia FineWeb2
af9c13333eb981300149d5ca60a8e9d659b276b9. Primul seed 20261026 reproduce
amprenta selecției originale și toate cele 178 de perechi formă–document.
Al doilea, 20261223, selectează alte grupuri de rânduri din aceleași fișiere.
Din 200.000 de documente examinate, 70.255 + 64.762 intră în intervalul
principal 2020–2024. 307 perechi distincte și 315 ocurențe. Textele și
URL-urile rămân private.

Fiecare registru limitează consumul la 480 MiB. Total primit 768.837.914
octeți, contabilizat 870.492.442 (830,17 MiB), inclusiv rezerve inițiale,
8 KiB per cerere și rezervarea nerecuperată la eșecul DNS. Plafon cumulat
960 MiB, sub 1 GiB. Contabilizare HTTP conservatoare, fără măsurarea
pachetelor TCP/TLS. Ambele extrageri au atins limita de documente.

## Filtre și comparație

Excludem documentele și gazdele din [auditul anterior](../2026-12-23-extra-contexts/README.md),
prefixul www și ferestrele identice după normalizarea spațiilor. În
new_hosts_only eliminăm și gazdele cu apariții ale celor cinci forme din
prima extragere. Două gazde distincte trebuie să admită același ID de sens
la grafia, lema, POS-ul, genul și numărul observate. Păstrăm filtrele
tehnice și de limbă pe fragment și propoziție. Gazdele nu garantează
independență editorială.

| Formă | Gazde noi în al doilea eșantion | Cu indiciu de participiu | Risc de supin | Gazde compatibile după filtre | Cu filtru textual suplimentar |
|---|---:|---:|---:|---:|---:|
| ghemuit | 40 | 18 | 4 | 17 | 9 |
| muls | 32 | 3 | 19 | 8 | 2 |
| utilizabil | 31 | 0 | 0 | 21 | 11 |
| învinețire | 2 | 0 | 0 | 2 | 2 |
| descojit | 0 | 0 | 0 | 0 | 0 |

Indiciile se pot suprapune. La aceste gazde noi există câte un document
per formă și gazdă. Filtrul part respinge VerbForm=Part sau auxiliarul
local pentru o formă participială din dexonline. Strict adaugă riscul de
supin după prepoziție, inclusiv „de muls”. E o euristică prudentă care
poate elimina și substantive. În total, pentru „muls” se trece de la 37
documente morfologic compatibile la 20. Filtrul prose, exploratoriu după
examinarea primei extrageri, cere diacritice în afara țintei și elimină
repetiții imediate și câteva indicii de spam. Nu dovedește coerența.

La „muls” unul dintre ultimele două exemple este o enumerare, posibil
substantiv. Nodul nominal anterior nu are definiție autonomă. Celălalt
conține „laptele matern muls”. Nu deducem că ambele folosesc adjectivul.
La „ghemuit” rămân trei ID-uri posibile. „Descojit” are doar cele două
documente inițiale. Filtrul detectează „le‑a descojit” și lasă „usturoi
descojit”, fără să avem o pereche nouă.

| Simulare pe final_oof | ≥2 pe 150 | ≥2 pe 50 | Exact 150 / 50 |
|---|---:|---:|---:|
| Politica actuală | 9 | 7 | 90 / 16 |
| Numai arhiva anterioară | 9 | 6 | 88 / 19 |
| Reextragere din primul eșantion | 9 | 4 | 88 / 20 |
| Exclusiv gazdele noi din al doilea | 9 | 3 | 88 / 20 |

Menținem celelalte decizii din [simularea 4→3](../2026-12-23-corpus-lexical/README.md).
Reverificăm numai „ghemuit”, „muls”, „utilizabil” și „învinețire”.
Controlul rămâne blocat. Cele patru erori mari evitate includ „împrejurare”
din afara testului. „Muls” aduce un acord exact. Varianta final_frozen
are 8/150 în toate scenariile, aceleași rezultate pe 50. Niciun scor uman
în filtrare. Documente noi, aceleași etichete și aceleași cuvinte selectate
retrospectiv. Nicio estimare de acuratețe pe întregul inventar.

## Reproducere

Din proiect, archive este calea absolută la build/d1. Reluarea folosește
aceleași registre persistente. Pentru verificare offline se omite collect.py.
Mediile sunt cele din auditul anterior.

```sh
set -e
export PYTHONPATH=src
q=docs/research/2026-12-23-fineweb-five
dir=docs/research/2026-12-22-context-1800
t="$archive/fineweb-five-2026-12-23"
py="$archive/exact-form-code/.venv/bin/python"
mkdir -p "$t"
"$py" "$q/collect.py" "$archive" "$t"
"$py" "$q/prepare.py" "$t"
"$archive/spacy-pos-env/bin/python" "$dir/observe.py" "$t" pos
"$archive/occurrence-language-env/bin/python" "$dir/observe.py" "$t" language
dest=$(mktemp -d)
"$py" "$q/report.py" "$t" "$dest"
"$py" "$q/verify.py" "$dest"
diff -qr "$q/results" "$dest"
```
