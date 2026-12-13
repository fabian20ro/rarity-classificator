# D1: frecvențe per milion și monotonie

2026-11-08.144/144 apeluri secvențiale; fără scoruri umane în prompt sau analiză,
fără evaluări noi ori modificări DB. **Gate-ul comportamental eșuează.**
Reprezentarea per milion schimbă distribuțiile, dar nu produce o reacție suficient
de stabilă la creșterea dovezilor. Nu justifică extinderea acestui format la200.

## Design înghețat înainte de inferență

12 forme, selectate fără etichete: trei cuantile wordfreq pozitiv și trei forme
cenzurate alese prin hash, separat din150/50.

-150: embrion, plastic, la, clevetitor, văietare, sezisa.
-50: recăpăta, furnică, otel, muls, împrejurare, rănire.

Patru forme fără definiții locale: furnică, împrejurare, muls, recăpăta. Lexicalul,
POS-urile și lipsurile rămân identice în toate profilurile; nu am inventat sensuri.

Două reprezentări: proporții brute (raw) și apariții per milion (ppm).
Doar cheia/unitatea frecvenței se schimbă; counts/numitori/docs/hosts/statusuri
rămân identice. Valoare lipsă rămâne null, nu0. Fără bin-uri sau praguri învățate.
Aceeași întrebare/rubrică Score și același decoder median în toate cazurile.

Șase profiluri per reprezentare:

| Profil | Rată | Count FineWeb | Documente | Hosturi |
|---|---:|---:|---:|---:|
| Observed | Din sursele existente | Original | Original | Original |
| Frequency low | 1ppm | 100 | 100 | 10 |
| Mid comun | 10ppm | 1.000 | 100 | 10 |
| Frequency high | 100ppm | 10.000 | 100 | 10 |
| Dispersion low | 10ppm | 1.000 | 1 | 1 |
| Dispersion high | 10ppm | 1.000 | 1.000 | 100 |

Numitor sintetic FineWeb100M tokeni; CoRoLa500M, counts500/5.000/50.000 la aceleași
rate. Wordfreq sintetizat la aceeași rată. Pe axa dispersiei, wordfreq și CoRoLa
rămân fixe; CoRoLa document_count rămâne indisponibil. Scenariile sunt explicit
ipotetice, pentru utilizări valide ale formei exacte și text românesc coerent,
cu perioadă/calitate constante. Nu sunt observații noi despre corpusuri.
Numele low/high, axa sau ordinea așteptată nu sunt trimise modelului.

12×6×2=144 cereri; centrul comun apelat o singură dată/reprezentare/formă.
Ordinea blocurilor fixată prin hash; fără reglaje sau inferențe după rezultate.

## Rezultate principale

La dovezi crescătoare, criteriul cere deplasarea distribuției către raritate mai
mică: F_high(k)≥F_low(k),k1..4. Toleranță numerică1e-6; abatere materială>1 punct
procentual de probabilitate. Mediana singură poate ascunde traversări ale CDF-ului.

| Axă / reprezentare | Abateri CDF numerice | Materiale | Inversări mediană | Forme receptive | Δ medie între capete |
|---|---:|---:|---:|---:|---:|
| Frecvență raw | 17/24 | 10/24 | 1 | 0/12 | +0,0170 |
| Frecvență ppm | 22/24 | 9/24 | 0 | 2/12 | −0,0553 |
| Dispersie raw | 17/24 | 1/24 | 0 | 0/12 | −0,0028 |
| Dispersie ppm | 17/24 | 0/24 | 0 | 0/12 | +0,0043 |

Δ negativ înseamnă deplasare către comun. „Receptiv” = scădere E[nivel]≥0,1 între
capete, criteriu euristic fixat înainte. Gate-ul cere minimum6/12 pe fiecare axă,
fără inversări mediane sau abateri CDF materiale în ppm și fără mai multe abateri
CDF materiale decât raw.

**10→9 abateri materiale nu reprezintă o îmbunătățire generală a monotoniei**:
încălcările numerice cresc17→22; responsiveness rămâne2/12 și0/12.
Distribuțiile nu sunt exact plate (`flat_pairs=0`), dar reacția dispersiei este mică.

Tipar important pentru ppm:

-1→10ppm scade E[raritate] pentru toate12 formele. Totuși5 perechi prezintă
  traversări CDF materiale: o parte din distribuție merge în direcția opusă.
-10→100ppm **crește E[raritate] pentru toate12**, cu +0,0144…+0,0461.
- Nicio mediană sintetică ppm nu se schimbă pe vreo axă:9 forme rămân la3,
 3 la2. Frecvența/dispersia pot varia fără ca nivelul afișat să arate contradicția.
- În raw, `embrion` are o inversare a medianei la mid→frequency_high.

Exemple ppm:

| Formă | E[nivel] la1ppm | La10ppm | La100ppm | Mediană |
|---|---:|---:|---:|---|
| embrion | 2,6602 | 2,6121 | 2,6567 | 2→2→2 |
| furnică | 2,8275 | 2,6816 | 2,7178 | 3→3→3 |
| otel | 2,6260 | 2,4831 | 2,5029 | 2→2→2 |
| împrejurare | 2,9629 | 2,8561 | 2,9022 | 3→3→3 |

P(nivel≤2),P(nivel≥4),P5 și E[nivel] sunt exportate pentru fiecare cerere,
nu interpretate ca probabilități calibrate de corectitudine.

## Aceeași informație reală, altă unitate

O singură schimbare de nivel din12: `otel`3→2. Media E[nivel] scade cu0,0928.
Acest rezultat dovedește sensibilitate la reprezentare, **nu corectarea scorului**;
nu am consultat etichetele umane pentru a declara câștig de acuratețe.
`la` se deplasează în sens opus în medie (+0,1179), cu mediana2 neschimbată.

Numărătorile reale rămân de suprafață: pot amesteca sensuri/POS, nume și texte
fără diacritice. Conversia per milion nu repară această problemă de sursă.

## Control exploratoriu suplimentar, fără apeluri noi

După rezultat, am comparat două profiluri existente: frequency_low_ppm →
dispersion_high_ppm. Rata,count,documentele și hosturile cresc toate de10 ori,
iar numărul de apariții/document rămâne1. Astfel nu izolăm frecvența la dispersie
constantă. Rezultat:5/12 abateri CDF materiale,3/12 forme receptive, Δ medie−0,0862.

Aceasta este o analiză **post-hoc**, separată de gate-ul inițial, fără modificarea
criteriilor sau a verdictului. Nu constituie o validare independentă.

## Verificare și limite

- D1 Omni2B F16, model hash neschimbat; context16384,parallel1;144/144 răspunsuri
 reușite, zero retries și zero suprapuneri. D1 propriu descărcat după rulare.
- RAM aproximată înainte de load21,05GiB; minim10,55GiB. Presiune OS:minimum54%
 liber. Qwen descărcat de2 ori conform acordului existent, fără eșecuri D1.
- Consum nativ maxim6747 tokeni, sub plafonul conservator9807; fără trunchiere.
 Interval prima–ultima cerere aproximativ1,58minute.
-242 inputuri protejate intacte. Payloadurile verificate față de proiecțiile
 înghețate; fracție/ppm, profiluri, rubrică și identități complete.
- Audit independent Decimal pentru toate144 distribuțiile, mediane și probabilități
 de coadă;144 comparații (96 adiacente,48 între capete), plus selecția prin cuantile/hash.
 CSV-urile numerice și raportul sunt identice byte-for-byte la replay; manifestele
 indică distinct calea exportului din care provin.
- TDD/regresii:17 teste noi; suită completă **1135passed,78skipped,479subtests**;
 Ruff PASS. Testul de mutare a sursei în timpul citirii verifică refuzul publicării;
 schema de receipt folosește `rarity_level`, nu `level`.

Monotonia de aici este un criteriu comportamental, nu o teoremă despre familiaritate.
Pe axa frecvenței, dispersia rămâne fixă; repetarea în aceleași documente nu implică
obligatoriu familiaritate mai mare. Insensibilitatea nu este identică unui răspuns
inversat sau unui scor greșit. Cele12 forme și exemplele sintetice nu estimează
acuratețea pe150/50 sau pe întreg inventarul. Nicio nouă etichetă de raritate creată.

## Decizie și pas următor

Păstrăm baseline-ul și scorurile umane. Gate FAIL: nu extindem acest format ppm
la200 și nu promovăm scoruri. Diagnosticul nu susține un câștig fiabil din schimbarea
unității; mecanismul intern al variației nu este demonstrat.

Recomandarea următoare: separarea rolurilor. Componenta deterministă gestionează
semnalele numerice; un eventual pilot D1 mai util testează **compatibilitatea formei,
sensului și POS-ului în contexte**, folosind auditul existent și opțiunea „neclar”.
Acest pilot ar evalua validarea dovezilor, cu etichetele de audit ținute în afara
promptului; nu ar transforma verdictul lexical direct în scor de raritate.
Auditul existent este o referință imperfectă, nu gold uman independent. Nicio
frecvență globală nu se corectează pe baza celor două fragmente păstrate/formă.
D1 simplu rămâne amânat; nicio nouă inferență făcută după cele144 cereri.

## Artefacte și regenerare

[Raport JSON](2026-11-08-d1-numeric-diagnostic/report.json),
[perechi/CDF](2026-11-08-d1-numeric-diagnostic/pairs.csv),
[probabilități pe profil](2026-11-08-d1-numeric-diagnostic/profile-metrics.csv),
[distribuții native](2026-11-08-d1-numeric-diagnostic/distributions.csv),
[aceeași informație](2026-11-08-d1-numeric-diagnostic/same-information.csv),
[control post-hoc](2026-11-08-d1-numeric-diagnostic/posthoc-joint.json),
[eșantion](2026-11-08-d1-numeric-diagnostic/sample.csv),
[protocol](2026-11-08-d1-numeric-diagnostic/protocol.json),
[audit independent](2026-11-08-d1-numeric-diagnostic/independent-audit.json).

Campania completă, cu cereri/corpusuri și jurnale, rămâne locală:
`/Users/fabian/git/word-rarity-classifier/build/d1/numeric-diagnostic-2026-11-08/`.
Fișierele corpus și cererile derivate rămân în regimul local de cercetare necomercială.

Din checkout și mediul Python al proiectului, pregătire fără inferență:

```sh
D1_ARTIFACTS=/Users/fabian/git/word-rarity-classifier/build/d1
PYTHONPATH=src python scripts/prepare_d1_numeric.py \
  "$D1_ARTIFACTS/usage-comparison-2026-11-08" \
  "$D1_ARTIFACTS/usage-evidence-2026-11-08/package" \
  "$D1_ARTIFACTS/numeric-diagnostic-reprepared"
```

Inferență nouă numai cu intenție explicită:
`PYTHONPATH=src python scripts/run_d1_score_experiment.py RUN_DIRECTORY`.

Analiză offline fără referințe umane:
`PYTHONPATH=src python scripts/compare_d1_numeric.py RUN_DIRECTORY NEW_OUTPUT_DIRECTORY`.

Pregătirea/analiza refuză suprascrierea. Campaniile păstrează receipts, hash-uri și
stop-on-failure; reluarea cu aceleași inputuri nu repetă cererile reușite.
