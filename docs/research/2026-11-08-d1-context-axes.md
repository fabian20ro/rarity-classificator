# D1: grafie, POS și sens — rezultat pe aceleași321 contexte

2026-11-08.963/963 apeluri secvențiale, fără erori. Descompunerea reduce abținerea,
dar respinge prea multe contexte eligibile. **Nu recomandăm integrarea automată.**

## Design fix și comparație corectă

Aceleași321 contexte/166 forme ca pilotul joint;125 forme din150 și41 din50 au
contexte disponibile. Trei treceri fixe, spelling→pos→sense, câte o întrebare
Choice/cerere. Aceeași proiecție word/lexical/context, verificată contra fiecărui
receipt anterior. Nicio etichetă/motiv/POS observat din audit, frecvență sau scor
uman în prompt. Toate sensurile, restricțiile și lipsurile locale păstrate.

Pe fiecare axă: compatible/incompatible/unclear (da/nu/neclar); argmax cu egalități
→ neclar. Orice incompatibil → respingere; toate compatibile → acceptare; restul
→ neclar. Nu agregăm probabilitățile prin produs sau medie. Nu condiționăm o
întrebare de răspunsul alteia. Coerența fragmentului este verificată pe axa sens.

Formatul native Choice și semnificația câmpurilor au fost verificate în
[documentația primară TypeSafe](https://docs.typesafe.ai/primitives/choice).
Documentația descrie evaluarea paralelă a întrebărilor grupate; am păstrat o singură
întrebare pe apel pentru cerința utilizatorului privind secvențialitatea.
Aceasta nu presupune că documentația Jev demonstrează calitatea D1 în română.

Referință: auditul anterior al asistentului, nu gold uman independent. Dataset
inspectat și reutilizat pentru dezvoltare. Niciun scor, audit ori count modificat;
nicio nouă evaluare umană. Nu deducem efectul asupra rarității sau inventarului.

## Rezultatul agregat

| Metrică | Joint anterior | Trei axe |
|---|---:|---:|
| Neclar |260/321 (81,0%)|27/321 (8,4%)|
| Acceptat |48|45|
| Respins |13|249|
| Eligibil acceptat |40/153|38/153|
| Eligibil respins |2/153|101/153|
| Respins în audit, acceptat de model |4/97|2/97|
| Nerezolvat în audit, acceptat de model |4/71|5/71|
| Acceptări confirmate de audit |40/48 (83,3%)|38/45 (84,4%)|
| Recall eligibile |26,1%|24,8%|
| Acord exact |118/321 (36,8%)|136/321 (42,4%)|
| Balanced agreement |43,95%|42,96%|

Creșterea acordului global vine din recunoașterea mai multor respingeri, în timp ce
eligibilele și cazurile nerezolvate sunt respinse excesiv. Nu este dovadă de
îmbunătățire generală.260→27 neclare înseamnă în principal conversie în respingere.

Matrice nouă: rând audit, coloană agregarea celor trei axe.

| Audit → rezultat | Compatibil | Incompatibil | Neclar |
|---|---:|---:|---:|
| Eligibil |38|101|14|
| Respins |2|90|5|
| Nerezolvat |5|58|8|

Comparație pereche:

-14 acceptări eligibile recuperate,16 pierdute:40→38.
- Nicio acceptare nouă a unei respingeri;2 eliminate,2 păstrate.
- O acceptare nouă a unui nerezolvat; cele4 vechi păstrate.
- Dintre260 neclare anterior:14 devin compatibile,220 incompatibile,26 rămân neclare.
- Dintre48 compatibile anterior:30 rămân,17 sunt respinse,1 devine neclar.
- Dintre13 respinse anterior:12 rămân respinse;1 eligibil este recuperat (`sex`).

## Separat150/50

| Metrică |150: joint→axe (242 contexte)|50: joint→axe (79 contexte)|
|---|---:|---:|
| Eligibil acceptat |37→33 din141|3→5 din12|
| Eligibil respins |2→94|0→7|
| Respins→acceptat |2→0|2→2|
| Nerezolvat→acceptat |3→3|1→2|
| Neclar |188→21|72→6|
| Acceptări eligibile câștigate/pierdute |12/16|2/0|
| Acord exact |32,2%→41,7%|50,6%→44,3%|

Nu extrapolăm lotul50, selectat istoric pentru ambiguitate, la întreg inventarul.
Acceptarea celor două contexte `otel` rămâne în lotul50.

## Axa problematică: POS

| Axă | Compatibil | Incompatibil | Neclar |
|---|---:|---:|---:|
| Grafie |169|147|5|
| POS |75|226|20|
| Sens |100|5|216|

Acestea sunt distribuții de decizii, **nu acurateți per axă**: auditul de referință
are un verdict agregat, nu un set independent de trei etichete gold.

Dintre153 contexte eligibile:

- POS respinge92; este singura axă negativă în63 dintre cele101 respingeri agregate.
- Grafia respinge37; este singura axă negativă în8.
- Sensul respinge2; este singura axă negativă în1.
-28 sunt respinse simultan pe grafie+POS;1 pe toate trei.

Axa sens susține84 eligibile, dar agregarea acceptă numai38. Diferența nu justifică
eliminarea retrospectivă a POS-ului: sensul acceptă și8 contexte respinse de audit.
Disjuncția respingerilor amplifică eroarea oricărei axe slab discriminate.

Toate93 contexte fără definiții rămân **neclare pe sens**, conform instrucțiunii.
Agregarea respinge82 prin grafie/POS:36 respinse anterior și46 nerezolvate anterior;
11 rămân neclare. POS-ul nu poate fi tratat ca regulă sigură de respingere în baza
acestui rezultat.106 contexte cu definiții POS incomplete includ cele93 fără
definiții; nu adunăm aceste categorii.

## Cazuri verificate din sursele existente

- `lăcuire`×2: substantive feminine în contexte de finisaj. Grafie și sens pozitive,
  POS negativ; ambele acceptări joint pierdute.
- `tanc`: vehicul militar, substantiv neutru explicit permis; POS negativ.
- `cioareci`: pantaloni, substantiv masculin plural permis; POS negativ în ambele.
- `meci`: două contexte de fotbal și același POS permis; unul negativ, unul pozitiv.
  Nu putem atribui cauza internă din distribuțiile native.
- `zonal` și `os`: utilizări eligibile respinse pe grafie. Problema nu este numai POS.
- `otel`×2: oțel industrial, definiție locală pentru hotel; **toate trei axele
  pozitive**. Consensul aceluiași model între întrebări nu este confirmare independentă.
- `pag` acronim și `dorian` prenume: acceptările greșite joint sunt eliminate.
- `sex`: utilizarea eligibilă este recuperată; `rahat` eligibil rămâne respins.
- `zirconiu`×2, `transportat` și `căldicel`×2: acceptate, deși referința păstrează
  sens/POS nerezolvate. Una dintre utilizările `căldicel` este acceptare nouă.
  Nu modificăm aceste audituri ca să creștem acordul.

Nu avem explicații native ale modelului. Biasul către „nu” poate ține de formulare,
limbă, complexitatea metadatelor sau recunoașterea gramaticală; experimentul localizează
axa problematică, nu demonstrează mecanismul intern. Nicio excepție pe cuvinte adăugată.

## Recomandare actualizată

1. Nu integrăm verdictul celor trei axe și nu schimbăm baseline-ul numeric,
   scorurile, corpus counts sau controlul uploadului.
2. Următorul experiment propus: **recunoașterea POS-ului observat**, prin Choice cu
   categorii gramaticale explicite și neclar, fără întrebarea globală „este compatibil?”.
   Apoi comparare deterministă cu POS-urile locale normalizate, păstrând separat
   sursa originală, numărul, participiul/supinul și restricțiile. Nu inventăm POS
   sau sensuri lipsă și nu confundăm categoria largă cu o restricție confirmată.
3. Întâi diagnostic limitat pe contexte deja existente, cu protocol înghețat și
   referințele ascunse; fără altă rundă de evaluare pentru utilizator. Scopul este
   să distingem recunoașterea greșită a POS-ului de compararea greșită a metadatelor.
   Informațiile `observed_pos` din audit pot fi folosite numai după inferență și
   doar unde sunt explicite; rămân referințe ale asistentului, nu gold independent.
4. Grafia și sensul necesită în continuare verificare: `otel` rămâne un eșec clar.
   Recunoașterea POS corectă, singură, nu certifică identitatea lexicală.
5. Păstrăm rezultatul acestei reguli fixe. Nu ajustăm praguri sau eliminăm o axă
   după rezultate și apoi pretindem validare pe același set.

Noul diagnostic POS nu a fost implementat/rulat în această iterație.

## Verificări și artefacte

-12 teste suplimentare (inclusiv varianta de pregătire):1161passed,78skipped,
  479subtests; RuffPASS. Teste red→green pentru variante, agregare CSV, înghețare
  și refuzarea baseline-ului cu alt model. Regresii joint păstrate.
-963 cereri, aproximativ406,6sec prima→ultima, fără suprapuneri/retries/eșecuri.
  RAM proxy21,61GiB înainte; minim9,40GiB înaintea cererilor. Qwen Splash
  descărcat7 ori conform acordului; instanța D1 proprie descărcată la sfârșit.
- Tokeni max6077, sub bound10442 și context16384; model d1-omni-2b F16/runtime
  identice cu baseline.742 inputuri protejate neschimbate; nicio operație DB.
- Toate receipts/payloadurile verificate; baseline revalidat prin codul original
  f3f1f08 fără rescrierea manifestului. Codul comparatorului nou este înregistrat.
- Audit independent al celor963 răspunsuri confirmă matricea și cauza pe axe.
  Replay offline al tuturor rapoartelor: identic byte-for-byte.

[Plan](../plans/2026-11-08-d1-context-axes.md),
[comparație per context/axă](2026-11-08-d1-context-axes/comparison.csv),
[raport](2026-11-08-d1-context-axes/report.json),
[verificare](2026-11-08-d1-context-axes/verification.json),
[protocol](2026-11-08-d1-context-axes/protocol.json).
Fragmentele și cererile brute rămân local în
`/Users/fabian/git/word-rarity-classifier/build/d1/context-axes-2026-11-08`.

Din checkout, `PYTHONPATH=src`, Python-ul proiectului:

```sh
# Pregătire fără inferență; director nou, baseline/revizie explicite:
python scripts/prepare_d1_compatibility.py \
  ../usage-comparison-2026-11-08 ../usage-evidence-2026-11-08/package NEW_RUN \
  --axes --baseline ../context-compatibility-2026-11-08 --baseline-revision f3f1f08
# Numai pentru o nouă rulare autorizată;963 apeluri:
python scripts/run_d1_score_experiment.py NEW_RUN
# Replay exclusiv offline; nu încărca modelul pentru regenerarea raportului:
python scripts/compare_d1_compatibility.py ../context-axes-2026-11-08 NEW_REPORT
# Verificare independentă a pilotului istoric, după schimbarea codului:
python scripts/compare_d1_compatibility.py ../context-compatibility-2026-11-08 \
  NEW_JOINT_REPORT --implementation-revision f3f1f08
```

Pentru replay după alte modificări de cod, verificatorul acceptă revizia Git
explicită a implementării înghețate. Fiecare blob trebuie să corespundă digestului
original; nu există o opțiune de ignorare a hash-urilor.
