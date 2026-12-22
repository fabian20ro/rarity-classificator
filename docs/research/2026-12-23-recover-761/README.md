# Recuperare lexicală · 23 decembrie 2026

[Forme](results/forms.csv) · [Proveniență și excluderi](results/paths.csv) ·
[Selecția anterioară](../2026-12-22-context-1800/README.md)

**Păstrăm scorurile.** 761 de forme fallback fără sens eligibil în
indexul anterior, 1.536 de ocurențe în aceleași 1.522 perechi formă–document.
Nicio etichetă nouă. Acoperirea măsoară compatibilitatea gramaticală.
Nu avem confirmarea că autorii au folosit sensul candidat.

| POS | Forme | Cu definiție autonomă | Candidat comun | Candidat comun unic |
|---|---:|---:|---:|---:|
| Substantiv | 536 | 520 | 509 | 286 |
| Adjectiv | 178 | 173 | 173 | 133 |
| Verb | 47 | 47 | 47 | 20 |
| Total | 761 | 740 | 729 | 439 |

1.309 perechi formă–sens, dintre care 1.282 compatibile pe ambele gazde.
290 de forme au mai mulți candidați comuni. 11 substantive pierd toți
candidații la verificarea morfologiei. De exemplu, spaCy indică feminin
singular pentru „deșeu”. Poate fi eroare de analiză. La „oncolog” marcajul
feminin asociat cu rar poate descrie o variantă. Filtrul conservator
blochează cazul până la clarificarea domeniului etichetei.

## Surse și limite

[Arhiva oficială dexonline](https://dexonline.ro/static/download/dex-database.sql.gz),
versiunea HTTP din 22 decembrie 2026, 383.443.696 octeți, amprentă în
extract.py. [Instrucțiuni](https://wiki.dexonline.ro/wiki/Instruc%C8%9Biuni_de_instalare)
și [licență](https://dexonline.ro/licenta). Antetul arhivei indică GPL-2.0-or-later.
Păstrăm local textele și arhiva. În Git includem identificatori, metadate,
amprente și rezultate. Nu descărcăm pagini individuale. Fără execuție SQL.

- 796 leme dexonline pentru 761 de grafii. Păstrăm diacriticele și cerem
  legătura principală Lexeme → EntryLexeme → Entry finalizată → TreeEntry
  → Tree vizibil → Meaning cu MeaningSource. Cerem grafia și în antete.
  Păstrăm ID-urile strămoșilor și etichetele moștenite. ID-urile surselor
  și denumirile sunt mulțimi ordonate separat. Atribuirea exactă se face
  prin Source.id. Amprenta acoperă reprezentarea internă decodată.
- 1.302 sensuri structurate. Alte șapte articole simple din DEX '96 și DEX '98
  (prefix D) au antet, POS și gen explicite. Excludem trimiteri,
  articole numerotate și calificative necunoscute din această recuperare.
  Un sens gol cu relații lexicale rămâne exclus.
- Refolosim aceeași ocurență, lemă și POS. Verificăm modelul LOC,
  genul inclusiv acordul neutrelor, restricțiile explicite de număr,
  articularea și persoana pentru forme finite unipersonale. Excludem
  sensurile exclusiv intranzitive din paradigmele VT. Păstrăm etichetele
  reflexive, de registru și domeniu. Nu verificăm sintactic regimul
  verbului sau dezambiguizarea în propoziție. O potrivire per document
  este suficientă pentru același ID prin aceeași cale lexicală.
- Sintagmele rămân separate. Căutăm substantiv la singular, eventual
  articulat sau în genitiv-dativ, opțional „de”, apoi ținta la poziția
  exactă. Numai pentru tiparul explicit din definiție. Șase forme au o
  sintagmă repetată. „Ipotecar”, „jubiliar” și „locațiune” au și alte
  sensuri candidate. „Acetic”, „fosforic” și „preempțiune” adaugă trei
  forme. Total cu sintagme 732. „Nație” are sens candidat prin antetul
  comun. „Remis” are numai model participial PT, exclus pentru adjectiv.
- 29 fără dovadă comună inclusiv sintagme. Pe lângă cele 11 substantive,
  șase forme nu au căi de sens sau expresie, opt au doar discrepanțe
  de lemă, antet sau POS, trei numai noduri goale și una expresii
  nepotrivite tiparului. Absența dovezii nu indică raritate.

## Urmează

Repetăm aceeași extracție pe cele 200 de controale existente, separat pe
150 și 50, fără scoruri în selecție. Verificăm câte au contexte auditate
și câte potriviri false rămân chiar cu un singur candidat. Menținem
sintagmele separat și investigăm cele 11 conflicte de morfologie înainte
de orice schimbare a politicii. Lotul de 761 nu măsoară acuratețea.

## Reproducere

Python 3.11, director privat work cu dex.sql.gz original, old cu docs.csv
și occurrences.csv din auditul precedent. URL-ul arhivei se actualizează.
O versiune nouă oprește reproducerea. definitions.csv rămâne în work.

```sh
set -e
export PYTHONPATH=src
b=docs/research/2026-12-23-recover-761
for part in extract trees phrases
do
  python "$b/$part.py" "$work"
done
python "$b/audit.py" "$work" "$old" "$work/results"
python "$b/check.py" "$work" "$work/results"
diff -qr "$b/results" "$work/results"
```
