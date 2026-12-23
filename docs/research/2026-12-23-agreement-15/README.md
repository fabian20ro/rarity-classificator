# Acord pe cele 15 forme care pierdeau dovada dublă

[Simularea precedentă](../2026-12-23-conflict-1800/README.md) a identificat
15 forme și 18 ocurențe în conflict. Numai două forme prezintă un
dezacord clar în text. Ambele treceau și baza prose. Nu modificăm scoruri
sau verdicte. Nici acordul corect nu confirmă sensul.

| Diagnostic | Ocurențe | Forme distincte în categorie |
|---|---:|---|
| Dezacord articol–substantiv | 2 | frotiu, încrucișare |
| Gen sau număr greșit în spaCy | 3 | inelar, pecete |
| Verb tratat ca substantiv | 2 | microscopic, referențial |
| Regula aplicată unui raport nepotrivit | 2 | satisfacere, întemeietor |
| Legătură adjectivală incertă | 6 | axiologic, convex, intramuscular, nefondat, semestrial |
| Partener absent la grafia exactă | 3 | convex, preexistent, prospectiv |

„Convex” apare în ultimele două rânduri, cu parteneri diferiți. În total,
două forme cu dezacord clar, patru cu erori de analiză, două cu probleme
ale regulii și șapte incerte. La nivelul bazei prose, cele 11 forme sunt
repartizate 2 / 4 / 2 / 3 în aceeași ordine.

## Ce arată comparația

- „o frotiu” și „un încrucișare” au articole nehotărâte adiacente.
  Neutrul „frotiu” cere masculin la singular, „încrucișare” feminin.
  Dezacordul există chiar în fragment. Nu deducem raritatea din el.
- În „vierme inelar”, spaCy dă feminin plural pentru „vierme”.
  Flexiunile indică masculin singular. „Pecete” este feminin singular
  în ambele ocurențe, compatibil cu „această” și „o”. spaCy dă plural.
- „predomina” și „trăiești” au numai flexiuni verbale la grafia salvată.
  Prima legătură traversează inclusiv punctul dinainte de „microscopic”.
  La „trăiești referențial” este posibilă utilizarea adverbială.
- În „a căror satisfacere”, pluralul lui „căror” ține de antecedent.
  În „cea a cărui întemeietor”, „cea” este pronume la trei poziții
  distanță. Relația det a declanșat o comparație nepotrivită. Pot
  exista alte probleme în fragment, fără a justifica această comparație.
- La „nefondat” apare „apelul” ca alternativă la „apelanta”, la
  „semestrial” apare „stagiul”, iar la „intramuscular” unul dintre texte
  conține „tratamentul”. Cele două relații pentru „intramuscular” rămân
  incerte. La „axiologic” textul este fragmentat. Pentru „convex”,
  „dreapta” poate avea alt rol, iar „fotogaleria” lipsește din extrasul
  exact. La „preexistent” și „prospectiv” lipsesc „brugada” și „urmariti”.
  Nicio restaurare de diacritice sau reatașare automată.

## Limite și reproducere

Reanalizăm cu spaCy ro_core_news_sm 3.7.0 fragmentele arhivate după
hash și poziție. Extragem din copia dexonline verificată prin SHA-256
toate flexiunile exacte pentru ambii termeni. Comparăm perechi de gen și
număr în același POS, cu modelul P pentru forme pronominale și determinanți.
Folosim genul flexiunii, inclusiv la neutre. M/F și S/P indică masculin,
feminin și singular, plural. Semnul ? indică trăsătură absentă.
Păstrăm toate lemele posibile, fără a presupune că o flexiune atestă
relația sintactică. Diagnosticul este retrospectiv pe aceste perechi.
Nicio etichetă de evaluare nouă.

[Perechi spaCy](results/pairs.csv) · [Flexiuni și ID-uri](results/dex.csv) ·
[Comparație](results/comparison.csv)

Din proiect, archive indică directorul privat build/d1. Citire gzip
locală fără execuție SQL.

```sh
set -e
base=docs/research/2026-12-23
j=$base-agreement-15
dest=$(mktemp -d)
export PYTHONPATH=src:$base-agreement:$base-recover-761
py="$archive/exact-form-code/.venv/bin/python"
"$archive/spacy-pos-env/bin/python" "$j/pairs.py" "$archive/context-1800-2026-12-22" "$dest"
"$py" "$j/forms.py" "$archive/recover-761-2026-12-23" "$dest"
"$py" "$j/compare.py" "$dest"
diff -qr "$j/results" "$dest"
```
