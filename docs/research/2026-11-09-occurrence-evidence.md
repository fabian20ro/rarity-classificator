# Legături candidate cu sensuri, limbă și calitate

2026-11-09. Implementat cu TDD, rulat offline pe contextele existente.
**Pachetul per ocurență este util; filtrele testate nu justifică promovarea.**
Elimină o acceptare greșită, dar pierd trei acceptări eligibile. Scorurile umane,
raritățile, frecvențele și DB-ul rămân intacte.

## Ce este implementat

Aceleași321 contexte /166 forme:242 din lotul150,79 din50. Din observațiile spaCy
salvate rezultă335 ocurențe, inclusiv3 fără token aliniat. Nu am rerulat spaCy,
D1 sau alt LLM și nu am cerut evaluări noi.

`links.csv` leagă fiecare ocurență de fiecare sens local: context_id, offset prin
occurrence_id, word_id/formă, index/hash sens, definiție și metadatele originale.
`occurrences.csv` păstrează tokenul nativ, offseturile, hash-ul contextului/lexicalului,
numărul de candidați, segmentul analizat prin offset/hash, limba și riscurile de
suprafață. Proveniența este verificată înainte/după și legată de controlul spaCy.

Legăturile sunt **candidați morfosintactici**, nu sensuri confirmate:

- POS comparat per sens, folosind normalizarea anterioară. O categorie permisă
  pentru un sens nu autorizează automat alt sens.
- `number_restriction` explicit comparat cu Number=Sing/Plur. Restricțiile unor
  sensuri diferite nu se reunesc. Lipsa morfologiei sau o valoare ambiguă→neclar.
- `grammar`, note de paradigmă, registru, gen, valență/reflexivitate și relația
  lexicală rămân păstrate. Nu sunt transformate în constrângeri globale.
- `semantic_status=unverified`; restricțiile verificate sunt explicit delimitate
  prin `restriction_scope=explicit_number_only`. Numărul potrivit nu dovedește sensul.

## Limba și calitatea au rezultate separate

Detector local [langid.py](https://github.com/saffsd/langid.py), versiune1.1.6,
97 limbi implicite, cu model statistic încorporat; fără LLM sau servicii externe.
Versiunea și licența BSD sunt documentate pe [PyPI](https://pypi.org/project/langid/1.1.6/).
Versiuni în `requirements/occurrence-language.txt`; mediu separat Python3.11.16,
numpy1.26.4, aproximativ59MiB. Model/code SHA în protocol.625 clasificări locale
unice, secvențiale, cu receipts reutilizabile; eșecul tehnic nu devine neclar.

Limba segmentului care conține ocurența este separată de cea a întregului fragment.
Segmentare fixă la `.?!;` și newline; fără rescrierea textului sau restaurarea
diacriticelor. Minimum5 secvențe alfabetice/30 litere pentru un semnal. Scorurile
brute și diferența dintre primele două clase sunt păstrate, nu numite probabilități
calibrate. Clasarea non-ro este un semnal, nu certitudine; dezacordul local/global
este explicit. Niciun prag nu a fost ajustat după rezultate.

Calitatea verifică numai indicii generice de suprafață: ocurență în URL/domeniu,
segment foarte scurt,4 tokeni consecutivi identici, markup, caractere deteriorate,
fracție mică de litere. `semantic_quality=unverified` și când nu există indicii.
Nu folosim motivele auditului, excepții per cuvânt sau etichete pentru detector.

## Acoperire

| Diagnostic |150|50|Total|
|---|---:|---:|---:|
|Contexte|242|79|321|
|Ocurențe|254|81|335|
|Legături ocurență–sens|1943|76|2019|
|Legături candidate|1142|52|1194|
|Legături excluse structural|752|24|776|
|Legături neclare|49|0|49|
|Ocurențe fără sensuri locale|34|59|93|
|Ocurențe fără candidat structural|30|4|34|
|Ocurențe cu semnal non-ro|11|2|13|
|Ocurențe cu limbă insuficientă|18|4|22|

199 ocurențe au cel puțin un candidat (în188 contexte),6 au numai legături neclare,
3 sunt nealiniate. Cele93 fără sensuri și34 fără candidat nu dovedesc inexistența
unui sens valid; sursa lexicală nu este exhaustivă. Excluderea unui candidat se
bazează pe observația POS imperfectă, nu pe o nouă adjudecare umană.

**Număr:**21 potriviri, zero contradicții,1998 legături fără restricție explicită.
Cele21 teste provin din9 sensuri distincte la dorian, pinot, sărăcie, stat și tău;
nu sunt21 validări independente. Toate sunt pe150.124 legături păstrează `grammar`
neverificată. Nu afirmăm că toate restricțiile morfologice sunt validate.

Limbă:300 semnale ro,13 non-ro,22 fragmente insuficiente. Calitate:9 ocurențe cu
risc,326 fără indiciu de suprafață. Toate9 sunt segmente scurte;3 dintre ele sunt
și ocurențe în domenii. Niciun indiciu nu certifică incoerența semantică.

## Comparație fixată înainte de rulare

Control: POS spaCy + grafie/sens D1 salvate. Niciun apel D1 nou. Variantele pot
numai să transforme o acceptare istorică în neclar; nu introduc acceptări sau
respingeri noi. Prin urmare măsurăm costul abstinenței, nu corectarea sensului.

- Binding: fiecare ocurență trebuie să aibă minimum1 candidat morfosintactic.
- Limbă: semnal non-ro în oricare ocurență cere abstinență.
- Calitate: indiciu de suprafață în oricare ocurență cere abstinență.
- Combinat: reuniunea celor trei motive.

| Variantă |Acceptări eligibile pierdute|Acceptări respinse în audit eliminate|Acceptări nerezolvate eliminate|
|---|---:|---:|---:|
|Binding|0|0|0|
|Limbă|3|1|0|
|Calitate|0|0|1|
|Combinat|3|1|1|

Toate modificările sunt pe150. Binding nu schimbă nimic: toate acceptările
istorice aveau deja candidați, iar numărul explicit nu separă cazurile acestui lot.

| Acceptări: control → combinat |150|50|Total|
|---|---:|---:|---:|
|Eligibile în audit|66→63|5→5|71→68|
|Respinse în audit|3→2|3→3|6→5|
|Nerezolvate în audit|4→3|0→0|4→3|
|Abstinențe totale|58→63|9→9|67→72|

Matrice combinată, rând audit, coloane acceptat/respins/neclar:

| Audit |Acceptat|Respins|Neclar|
|---|---:|---:|---:|
|Eligibil|68|45|40|
|Respins|5|80|12|
|Nerezolvat|3|48|20|

Acordul acceptărilor crește87,7%→89,5%, dar recall-ul eligibilelor scade46,4%→44,4%
iar acordul total53,0%→52,3%. Procentul acceptărilor poate crește prin renunțarea
la exemple bune; nu este suficient pentru promovare.

## Cazuri și limite

- `flanc`: segmentul francez este identificat ca franceză, deși fragmentul include
  și română. Acceptarea respinsă în audit devine neclară.
- `versant`, `cioareci`, `implementa`: segmente românești eligibile în audit sunt
  clasificate es/sl/it; pierdem trei acceptări utile. Grafia fără diacritice și
  fragmentarea sunt caracteristici observate, nu cauze demonstrate prin ablație.
- `zirconiu`: „piatra: zirconiu” este prea scurt; acceptarea nerezolvată devine
  neclară. Acesta nu este un fals pozitiv dovedit, ci incertitudine deja prezentă.
- `otel`×2 rămâne acceptat pentru contextul de oțel față de sensul hotel. POS-ul
  și numărul nu disting cele două semnificații.
- `sexual`, `caz`, `rănire` rămân acceptate de control; verificările de suprafață
  nu detectează incoerența semantică descrisă de audit.

Referințele sunt auditul existent al asistentului, nu gold independent. Nu există
etichete independente per sens/per axă pentru321 contexte. Loturile sunt deja
inspectate și50 este selectat pentru ambiguitate. Nu extrapolăm la inventar și
nu schimbăm etichetele după dezacorduri. Nicio clasificare nouă de raritate.

## Verificare și reproducere

33 teste noi TDD; suita1260 passed,78 skipped,479 subtests; Ruff PASS. Invarianța
față de schimbarea auditului verificată. Offseturi, sensuri, hash-uri și matrici
recalculate independent;2089 inputuri istorice și implementarea înghețată intacte.
Replay offline identic pentru comparison.csv/report.json.0 LLM/DB/spaCy calls.
Runnerul refuză conexiuni de rețea. Instalarea dependențelor precede experimentul.

[Artefacte versionate](2026-11-09-occurrence-evidence/): links.csv, occurrences.csv,
comparison.csv, report.json, protocol.json și verification.json. Contextele brute
și receipts complete rămân în build local; nu publicăm fragmentele corpusului.

Din checkout-ul activ:

```bash
uv venv --python 3.11.16 build/occurrence-language-env
uv pip install --python build/occurrence-language-env/bin/python -r requirements/occurrence-language.txt
TASK_DATA=/Users/fabian/git/word-rarity-classifier/build/d1
build/occurrence-language-env/bin/python scripts/run_occurrence_evidence.py \
  --contexts "$TASK_DATA/usage-evidence-2026-11-08/package/contexts.csv" \
  --lexical "$TASK_DATA/usage-evidence-2026-11-08/inputs-reviewed/lexical.csv" \
  --baseline docs/research/2026-11-09-spacy-pos/comparison.csv \
  --package "$TASK_DATA/occurrence-evidence-rerun/package" \
  --report "$TASK_DATA/occurrence-evidence-rerun/comparison"
```

Controlul necesită report.json lângă comparison.csv pentru validarea surselor.
Pentru raport fără inferență statistică: `--compare-only`, `--package` existent
și `--report` nou; Python-ul proiectului este suficient. Reluarea pachetului cu
același cod/input/model reutilizează receipts; eșec tehnic sau schimbare de cod
cere un director nou, fără suprascrierea artefactelor istorice.

## Recomandare

Păstrăm pachetul per ocurență pentru experimente. **Nu promovăm filtrele**: trei
acceptări utile pierdute pentru una greșită evitată. Nu ajustăm retrospectiv
pragurile langid și nu adăugăm regexuri pentru formele greșite cunoscute.

Următorul experiment cu valoare este verificarea sensului, nu altă reuniune de
POS-uri: ocurență exactă, candidați cu definiții și restricții separate, răspuns
sens candidat / niciun sens susținut / neclar; calitatea semantică într-un rezultat
separat. POS-ul și limba sunt dovezi imperfecte, nu condiții prezentate drept adevăr.
Acest pachet este pregătit pentru un viitor pilot D1 sau alt judecător, numai la
cerere separată; comparația va păstra aceleași321 contexte și raportarea150/50,
fără audit în input și fără evaluări umane noi.

Dacă rămânem strict offline, păstrăm baseline-ul și scorurile curente. Dovezile
existente nu justifică să declarăm sensurile confirmate sau filtrele sigure.
