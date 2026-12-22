# Căutare în fragmentele arhivate · 23 decembrie 2026

**Câștigul de patru erori mari evitate nu se confirmă independent.**
Acoperirea este insuficientă pentru a stabili dacă propunerile sunt greșite.
Păstrăm scorurile.

[Acoperire](results/coverage.csv) · [Potriviri](results/hits.csv) ·
[Ocurențe](results/occurrences.csv) · [Exemple de dicționar](results/dictionary.csv) ·
[Simulare](results/effects.csv) · [Amprente](results/inputs.json)

## Căutare

Am căutat forma exactă inclusiv în ferestre salvate pentru alte cuvinte.
Cele trei exporturi FineWeb conțin 63.873 + 1.105 + 5.803 = 70.781
ferestre. Verificare integrală față de fragmentele din checkpoint-uri.
Sunt extrageri din același eșantion. Documentele complete nu sunt
arhivate local. CoRoLa oferă frecvențe, fără concordanțe locale.

17 potriviri, dintre care 12 în cele zece documente inițiale. Excludem
documentele și gazdele inițiale ale celor cinci forme, inclusiv www,
și textele identice după normalizarea spațiilor. Rămân cinci documente
de pe cinci gazde noi. Refolosim spaCy și langid local, aceeași poziție,
aceleași filtre de limbă, calitate, lemă, POS, gen și aceleași ID-uri
de sens eligibile. Criteriul cere două gazde noi pentru același ID.

| Formă | Gazde noi | Candidați compatibili pe gazde noi | Observație |
|---|---:|---:|---|
| ghemuit | 1 | 0 | „m-am ghemuit” este participiu, fereastră locală scurtă |
| muls | 4 | 1 | un singur candidat adjectival, posibil supin |
| utilizabil | 0 | 0 | fără document suplimentar |
| învinețire | 0 | 0 | fără document suplimentar |
| descojit | 0 | 0 | control negativ fără replicare, două ferestre suplimentare din documentele vechi |

Pentru „muls”, o ocurență este participială, una nu are suficient text
local, iar cea nominală are nod lexical fără definiție autonomă.
În „bune de muls”, spaCy indică adjectiv. Construcția cu „de” poate
indica supinul. Chiar acceptând analiza automată rămâne o singură gazdă.
Nu am adăugat etichete. În exemplele structurate dexonline (Meaning tip 2)
apar 16 ocurențe „ghemuit” și 7 „muls”. Nu oferă gazde FineWeb independente.

## Efect asupra comparației anterioare

[Regula cu ambele filtre](../2026-12-23-corpus-lexical/README.md).
Simularea de sensibilitate retrage numai cele patru propuneri disputate
dacă nu au confirmare nouă. Restul deciziilor rămân fixe, inclusiv
blocarea lui „descojit”. Nu este o revalidare independentă a întregului lot.

| Scenariu | Erori ≥2 pe 150 | Erori ≥2 pe 50 | Exact pe 150 / 50 |
|---|---:|---:|---:|
| Politică actuală | 9 | 7 | 90 / 16 |
| Simulare anterioară | 9 | 3 | 88 / 20 |
| Cu confirmare pentru cele patru | 9 | 6 | 88 / 19 |

Se pierd corecțiile mari pentru „ghemuit”, „utilizabil” și „învinețire”,
precum și acordul exact la „muls”. Singura eroare mare încă evitată este
„împrejurare”, în afara celor patru. Cu final_frozen pilotul are opt
erori în toate scenariile, iar lotul de risc rămâne 7 → 3 → 6.

Următorul pas propus este o reextragere limitată din eșantionul original,
după verificarea bugetului. Păstrăm toate gazdele disponibile pentru cele
cinci forme și verificăm separat construcțiile „de + participiu”. Pentru
„descojit” există numai două gazde în frecvențele originale, deja utilizate.
Controlul necesită alt eșantion pentru gazde noi. Nicio descărcare acum.

## Reproducere offline

Din proiect, archive este calea absolută la arhiva privată build/d1.

```sh
set -e
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
u=docs/research/2026-12-23-extra-contexts
b=docs/research/2026-12-23-recover-761
dir=docs/research/2026-12-22-context-1800
v=$(mktemp -d)
py="$archive/exact-form-code/.venv/bin/python"
ln -s "$archive/recover-761-2026-12-23/dex.sql.gz" "$v/dex.sql.gz"
PYTHONPATH=src:$b "$py" "$u/search.py" "$v" "$archive"
"$archive/spacy-pos-env/bin/python" "$dir/observe.py" "$v" pos
"$archive/occurrence-language-env/bin/python" "$dir/observe.py" "$v" language
"$py" "$u/report.py" "$v" "$v/results"
diff -qr "$u/results" "$v/results"
```
