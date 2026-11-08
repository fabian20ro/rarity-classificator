# D1 Omni: lexical → frecvențe/dispersie → contexte

2026-11-08.600 cereri secvențiale,200 forme×3, fără scoruri umane în prompt,
fără evaluări noi sau modificări DB. Pachetul de dovezi și protocolul au fost
înghețate înainte de inferență. **Nicio variantă nu trece gate-ul față de baseline
sau controlul lexical nou.** C reduce modest erorile globale față de A, dar
înrăutățește nivelul1; rezultatul bun pe50 ascunde această regresie.

## Rezultate

Erori≥2 / exces total peste toleranța±1:

| Metodă | 150: erori≥2 | 150: exces | 150: MAE | 50: erori≥2 | 50: exces | 50: MAE |
|---|---:|---:|---:|---:|---:|---:|
| Baseline | 11 | 14 | 0,520 | 13 | 14 | 1,080 |
| Constant3 | 73 | 73 | 1,320 | 6 | 6 | 0,720 |
| D1 istoric, control A v2 | 43 | 45 | 1,120 | 7 | 8 | 0,800 |
| A: lexical corectat | 60 | 63 | 1,253 | 6 | 7 | 0,760 |
| B: A + frecvențe/dispersie | 58 | 63 | 1,247 | 5 | 5 | 0,740 |
| C: B + contexte eligibile | 56 | 60 | 1,220 | 5 | 5 | 0,740 |

A/B/C au aceeași rubrică și aceleași instrucțiuni; schimbă numai dovezile.
A este rulat proaspăt. Controlul istoric A v2 avea lexical diferit; diferența
față de acesta nu poate fi atribuită doar instrucțiunilor noi. Controlul istoric
B v2 are **același lexical corectat**:59/150 și6/50 erori≥2, față de60/150 și6/50
pentru A nou. Deci slăbiciunea controlului lexical exista deja; adaosul comun
de instrucțiuni pentru interpretarea corpusurilor nu o rezolvă.

Erori≥2 pe clasele protejate:

| Lot / adevăr | Suport | Baseline | D1 istoric A | A | B | C |
|---|---:|---:|---:|---:|---:|---:|
| 150 / nivel1 | 51 | 3 | 22 | 40 | 45 | 43 |
| 150 / nivel4 | 21 | 2 | 2 | 2 | 0 | 0 |
| 150 / nivel5 | 22 | 3 | 18 | 18 | 12 | 12 |
| 50 / nivel1 | 0 | — | — | — | — | — |
| 50 / nivel4 | 9 | 0 | 0 | 0 | 0 | 0 |
| 50 / nivel5 | 6 | 1 | 6 | 5 | 4 | 4 |

Nici A, B, nici C nu prezic vreun1 sau5. C produce115/150 și41/50 nivel3.
Nivelul5 rămâne slab:12/22 și4/6 erori severe, chiar dacă mutarea unor forme
5→predicție4 le aduce în toleranța acceptată. Baseline-ul este mai bun pe true5
în ambele loturi. Pe50, C depășește constant3 cu numai o eroare severă; MAE este
puțin mai slab. Lotul fără true1 nu poate verifica siguranța pentru uzul comun.

## Câștiguri și regresii pereche

| Schimbare | Lot | Forme schimbate | Erori≥2 evitate | Erori≥2 introduse |
|---|---|---:|---:|---:|
| B−A | 150 | 23 | 8 | 6 |
| C−B | 150 | 10 | 3 | 1 |
| C−A | 150 | 21 | 8 | 4 |
| B−A | 50 | 7 | 1 | 0 |
| C−B | 50 | 0 | 0 | 0 |
| C−A | 50 | 7 | 1 | 0 |

Frecvențele/dispersia cresc scorul de raritate pentru28 forme și îl scad pentru2,
în cele200. Este o asimetrie observată; nu demonstrează mecanismul intern al modelului.
Contextele scad scorul pentru9 forme și îl cresc pentru1, toate din150.

Exemple, fără schimbarea evaluărilor utilizatorului:

- B ajută `aalenian`, `dorian`, `eolit`, `preajm`, `sferoidizare`, `ștrecui`:
  adevăr5, predicție3→4. Pe50, `ștofă`:5,3→4.
- B introduce erori severe la `public`, `euro`, `masă`, `parc`, `succes`:
  adevăr1,2→3; `seif`:adevăr2,3→4.
- B agravează `fulg`, `elefant`, `război`:adevăr1,3→4.
- C recuperează `public`, `euro`, `parc`:adevăr1,3→2; introduce o eroare la
  `cât`:adevăr1,2→3. Fragmentul „cât despre…” exclus la audit nu a intrat în model;
  C primește numai fragmentul eligibil „atât…cât și…”.
- `ata`:adevăr5,2→3→3; `otel`:adevăr5,2→3→3. Ameliorarea cu un punct nu elimină
  eroarea severă. Fragmentele despre ață/oțel au rămas excluse, conform contractului.
- Pe true5 din50, `descojit`, `pustnici`, `otel`, `ozene` rămân la3; `clefăit`
  și `ștofă` sunt4. Nu atribuim automat5 unei absențe din corpus.

Cele109 forme fără context eligibil au payload B/C identic, distribuții native
identice și predicții identice. Așadar diferențele C−B observate apar doar când
se adaugă efectiv context. Cele7 forme din50 cu context eligibil nu își schimbă
nivelul; distribuțiile pot totuși varia fără schimbarea medianei.

## Execuție și verificare

- d1-omni-2b F16, aceeași amprentă de model ca anterior; Score nativ, mediană
  inferioară, fără calibrare/bias nou. Context16384,parallel1. Ordine fixă de
  blocuri150/A,50/B,150/C,50/A,150/B,50/C; nu randomizare per formă.
- RAM disponibilă aproximată înainte de load22,42GiB; minim în rulare13,57GiB.
  Gate-ul de rezervă a rămas satisfăcut. Qwen a fost descărcat de5 ori deoarece
  a reapărut extern; nicio întrerupere D1. D1 propriu descărcat în final.
- Generatorul local pe8000 refuza conexiunea. Politica explicită permite numai
  refuzul conexiunii ca serviciu absent; timeout/altă eroare sau sarcină activă
  opresc rularea. Nu a fost oprit niciun proces generator.
-600/600 răspunsuri reușite; zero suprapuneri de apeluri și zero retries.
  Aproximativ5,36 minute între prima și ultima cerere; mediană transport0,41s.
- Consum maxim observat6759 tokeni; sub plafonul conservator10332 și context16384.
  Plafonul folosește consumul nativ salvat pentru același lexical, limite în
  bytes ASCII pentru adaosuri și2048 rezervă; nu pretindem tokenizare exactă înainte
  de rulare. Contextele/sensurile nu au fost trunchiate.
-229 surse/protecții intacte. Audit independent pentru toate600 payloaduri,
  identități, rubrică, mediană din distribuții, tokeni și secvențialitate.
  Referințele/straturile/controlul istoric derivate și verificate separat față de
  pachet/receipts. Scorurile umane nu intră în collector sau runner.
- TDD și regresii:17 teste noi; suită completă cu guard offline
  **1118passed,78skipped,479subtests**. Ruff PASS. Replay-ul comparației offline
  produce comparison.csv/report.json/manifest.json identice byte-for-byte.

## Artefacte și repetare

[Comparație200 CSV](2026-11-08-d1-usage-comparison/comparison.csv),
[raport complet](2026-11-08-d1-usage-comparison/report.json),
[distribuții600 CSV](2026-11-08-d1-usage-comparison/distributions.csv),
[audit](2026-11-08-d1-usage-comparison/audit.json),
[protocol](2026-11-08-d1-usage-comparison/protocol.json),
[întrebare comună](2026-11-08-d1-usage-comparison/question.json),
[control lexical istoric potrivit](2026-11-08-d1-usage-comparison/matched-lexical-control.json).

Campanie locală, inclusiv cereri cu dovezi corpus, receipts, jurnale RAM și audit:
`/Users/fabian/git/word-rarity-classifier/build/d1/usage-comparison-2026-11-08/`.
Datele brute/derivate CoRoLa și fragmentele rămân locale în regimul de cercetare
necomercială deja acceptat; aici sunt numai rezultate ale modelului și agregate.

Pregătire fără inferență, din checkout și mediul Python al proiectului:

```sh
D1_ARTIFACTS=/Users/fabian/git/word-rarity-classifier/build/d1
PYTHONPATH=src python scripts/prepare_d1_usage_experiment.py \
  "$D1_ARTIFACTS/score-v2-2026-11-07" \
  "$D1_ARTIFACTS/usage-evidence-2026-11-08/package" \
  "$D1_ARTIFACTS/usage-comparison-reprepared"
```

Rulare numai când intenția este inferență nouă:
`PYTHONPATH=src python scripts/run_d1_score_experiment.py RUN_DIRECTORY`.
Pregătirea refuză un director existent; reluarea campaniei păstrează manifestul
și records, refuză cod/config/input schimbat și nu repetă rezultatele reușite.
Un eșec salvat blochează reluarea implicită.600 este buget de tentative, nu de succese.

Comparația offline folosește `scripts/compare_d1_score_experiment.py RUN_DIRECTORY
REFERENCE_CSV NEW_OUTPUT_DIRECTORY`. CSV-ul de analiză include human_level,
baseline_level,native_level,has_context,has_wordfreq; **nu este input de inferență**.
Aceste coloane de control/stratificare necesită proveniență externă verificată;
comparatorul generic nu le reconstruiește singur. Auditul campaniei face acest join.

## Decizie și recomandare

Păstrăm baseline și scorurile umane. B și C eșuează față de A prin regresia true1;
față de baseline regresia este mare pe150 și pe true5 în ambele loturi. Nu extindem
aceste prompturi la1.000 sau inventar. Cele50 și cele150 rămân loturi explorate,
nu o estimare independentă de acuratețe sau de câștig pentru întreg inventarul.

Următorul pas recomandat: **diagnostic limitat al reprezentării numerice**,
înaintea unui alt lot complet. Același lexical și aceeași informație numerică,
exprimate compact în apariții per milion și dispersie clară, cu lipsuri explicite;
fără praguri/etichete învățate din scorurile umane. Cifrele brute în notație
științifică pot fi greu de interpretat, dar aceasta rămâne o ipoteză.

Verificăm separat sensibilitatea monotonă: dacă frecvența și dispersia cresc
într-un set sintetic coerent, probabilitatea de familiaritate nu ar trebui să
scadă. Acesta este un test de comportament, nu o nouă evaluare umană sau o dovadă
de acuratețe. Un diagnostic mic poate decide dacă mai merită o comparație200.
Păstrăm un control cu informație neschimbată; orice compactare lexicală trebuie
să păstreze toate POS/sensurile/restricțiile. Nicio rulare suplimentară făcută aici.
