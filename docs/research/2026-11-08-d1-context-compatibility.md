# D1: compatibilitate formă/sens/POS — pilot321

2026-11-08. Implementare TDD;321/321 apeluri secvențiale,166 forme cu contexte
existente din loturile150/50. Rezultat: prea multă abținere și câteva acceptări
clar incompatibile cu dovezile furnizate. Nu recomandăm integrarea automată.

## Ce măsurăm

Native Choice: compatible / incompatible / unclear. Promptul conține numai
forma exactă, toate dovezile lexicale disponibile și fragmentul. Nu conține
eticheta/motivul auditului, POS-ul observat de auditor, frecvențe sau scoruri umane.
Definițiile sunt source-bounded, nu exhaustive. POS absent din lista furnizată
înseamnă în afara contractului acestui experiment, nu invaliditate în română.

Referința este auditul anterior al asistentului, nu gold uman independent. Cele321
fragmente provin din166 forme;155 forme au două fragmente. Primele două fragmente
nu sunt eșantion aleatoriu al tuturor utilizărilor. Nu deducem precizia corpusului
sau scoruri de raritate din acest pilot. Auditul și scorurile rămân intacte.

## Matrice și acoperire

Rând = audit; coloană = D1. `unclear` înseamnă neclar, nu eșec tehnic.

| Audit → D1 | Compatibil | Incompatibil | Neclar | Total |
|---|---:|---:|---:|---:|
| Eligibil |40|2|111|153|
| Respins |4|11|82|97|
| Nerezolvat |4|0|67|71|
| Total |48|13|260|321|

- Acord exact118/321=36,8%; balanced agreement43,95%.
- Abținere260/321=81,0%; decizie fermă61/321=19,0%.
- Acceptări confirmate în audit40/48=83,3%; recall40/153=26,1%.
  Alte4 acceptări contrazic respingeri și4 depășesc audituri nerezolvate.
- Dintre toate61 decizii ferme,51 sunt în acord cu auditul:83,6%.
  Metricul `decisive_agreement` exclude cele4 referințe neclare și este51/57=89,5%;
  acest procent nu este acuratețea pe321 contexte și nu trebuie prezentat izolat.
- Clasificatorii constanți ar avea acord47,7% (tot compatibil),30,2% (tot incompatibil),
  22,1% (tot neclar). Primul ar accepta toate97 respingerile și71 cazuri neclare;
  acordul global singur nu este un criteriu bun de acceptare.
-30 forme primesc decizii diferite între contexte; acest lucru poate fi corect,
  fiindcă forma poate avea utilizări diferite. Nu îl numim automat instabilitate.

## Separat150/50

Nu toate formele au contexte locale:125/150 și41/50. Celelalte34 nu au primit
contexte inventate. Niciun scor de raritate nu a fost cerut sau modificat.

| Lot | Contexte / forme | Acord exact | Neclar | Acceptări confirmate | Respins→acceptat | Nerezolvat→acceptat |
|---|---:|---:|---:|---:|---:|---:|
|150|242 /125|78/242=32,2%|188/242=77,7%|37/42=88,1%|2|3|
|50|79 /41|40/79=50,6%|72/79=91,1%|3/6=50,0%|2|1|

Acordul mai mare pe50 vine în mare parte din36 cazuri neclare care rămân neclare.
Nu indică performanță semantică mai bună. Lotul50 este mic și selectat istoric
pentru ambiguități; nu reprezintă inventarul complet.

## De unde vine neclaritatea

-93 contexte/48 forme fără definiții:93 neclare. Auditul respinsese40 dintre ele
  pe indicii de grafie/POS/nume/zgomot; D1 nu face aceste respingeri clare.
-106 contexte/55 forme cu cel puțin un POS fără definiție:103 neclare. Categoria
  include cele93 fără definiții; nu adunăm cele două numere.
- Chiar dintre228 contexte cu definiții,167 rămân neclare (73,2%). Lipsurile
  lexicale explică o parte a rezultatului, nu totul.
- Instrucțiunea agregată cere simultan grafie, POS, sens, restricții și calitate
  a textului. Ipoteză pentru următorul experiment: separarea acestor judecăți
  poate localiza cauza abținerii. Pilotul actual nu demonstrează mecanismul intern.

## Divergențe importante — verificare offline a dovezilor existente

| Formă | Cazuri | D1 / audit | Interpretare |
|---|---:|---|---|
|otel|2|compatibil / respins|Fragmente despre metal; definiția este varianta lui hotel. Eroare clară față de grafia și sensul furnizate.|
|pag|1|compatibil / respins|Acronim pentru un material chimic; sensurile locale descriu animalul/coloritul ori pajul.|
|dorian|1|compatibil / respins|Prenume de persoană; sensurile privesc dorienii și dialectul.|
|zirconiu|2|compatibil / neclar|Utilizare de bijuterie; definiția locală confirmă metalul, nu explicit sensul comercial. Acceptare fără suport suficient.|
|transportat|1|compatibil / neclar|Supin, față de metadata mixtă substantiv/participiu. Problemă de acoperire și granularitate POS.|
|căldicel|1|compatibil / neclar|Metaforă spirituală, față de definiția minimală „diminutiv al lui cald”. Lipsă de suport local explicit.|
|sex|1|incompatibil / eligibil|Categoria biologică este susținută de definițiile disponibile. Respingere nejustificată de dovezi.|
|rahat|1|incompatibil / eligibil|Utilizare depreciativă susținută de sensul familiar/extins. Nu putem atribui cauza unui filtru de siguranță doar din distribuție.|

D1 acceptă și contexte susținute, de exemplu pentru diorit, zonal, meci sau chimir.
Respinge11 dintre97 contexte respinse în audit. Pentru ata, carter, ac și pustnici
alege neclar, fără a accepta utilizările divergente, dar fără a identifica ferm
incompatibilitatea. Ambele contexte cu „mai ales” rămân neclare deși POS-ul de
locuțiune adverbială este prezent în dovezile furnizate.

Aceste exemple explică rezultatele; nu au fost adăugate ca răspunsuri în prompt.
Nu corectăm automat cele4 referințe neclare pentru a crește acordul.

## Recomandare și leftovers

1. Păstrăm componenta numerică deterministă și baseline-ul existent. Acest pilot
   nu schimbă nici scoruri, nici frecvențe și nu deschide uploadul.
2. Următorul experiment propus: același input complet, întrebări Choice separate
   pentru grafie/tipul apariției, POS, sens/restricții și coerența fragmentului;
   fiecare cu da/nu/neclar. Regula finală predeclarată: compatibil numai dacă toate
   axele sunt susținute; incompatibil la o contradicție clară; altfel neclar.
   O lipsă de definiție blochează confirmarea sensului, dar nu anulează o
   contradicție clară de grafie sau POS. Fără listă de excepții pe cuvinte.
3. Comparăm aceleași contexte și același contract, cu controlul acestui pilot.
   Raportăm separat recuperarea eligibilelor, respins→acceptat, abținerea și
   sprijinul per axă. Scăderea abținerii fără controlul acceptărilor greșite
   nu este un succes. Înghețăm protocolul înaintea oricărei noi inferențe.
4. Datele au fost deja inspectate; experimentul ulterior va fi de dezvoltare,
   nu validare independentă. Nicio cerere de evaluări umane suplimentare.
   Nu reglăm acum un prag de probabilitate pe cele8 acceptări divergente.
5. Context suplimentar și POS mai precise pot rămâne necesare. Nu inventăm sensuri
   și nu extrapolăm verdictul pe două fragmente la toate aparițiile din corpus.

Experimentul descompus nu a fost rulat în această iterație.

## Implementare și verificare

- Modul semantic separat de Outcome/raritate1–5; reutilizare preflight D1 și
  lifecycle runner. CSV-first, trei probabilități, ties→unclear; validare strictă.
- Intenție durabilă înainte de HTTP; checkpoint invalid/eșuat blochează reluarea
  implicită. Replay valid nu repetă cereri. Surse/config/model/request verificate.
-14 teste noi.1149passed,78skipped,479subtests; Ruff PASS. Suita completă a rulat
  cu guard offline/DB. Două lacune de proveniență semnalate la review, reproduse
  prin teste red și corectate înaintea înghețării/rulării.
-321 cereri reușite, aproximativ135sec de la prima la ultima; fără suprapuneri,
  retries sau etichete de audit în payload. RAM înainte21,85GiB, minim13,16GiB
  în timpul cererilor; sunt proxy-urile runnerului, nu memorie garantată.
- D1 d1-omni-2b F16, runtime16384/parallel1; tokeni max6090, sub bound10522.
  Qwen Splash reapărut și descărcat de3 ori conform acordului existent.
  Instanța D1 proprie descărcată după run.403 inputuri protejate neschimbate.
- Comparator offline replay identic byte-for-byte; matrice recalculată independent
  din receipts. Fără modificări DB; conexiunea psycopg blocată în runner.

## Artefacte și regenerare

[Plan](../plans/2026-11-08-d1-context-compatibility.md),
[comparație per context](2026-11-08-d1-context-compatibility/comparison.csv),
[raport complet](2026-11-08-d1-context-compatibility/report.json),
[verificare](2026-11-08-d1-context-compatibility/verification.json),
[protocol](2026-11-08-d1-context-compatibility/protocol.json),
[întrebare](2026-11-08-d1-context-compatibility/question.json).

Date brute și receipts rămân local în
`/Users/fabian/git/word-rarity-classifier/build/d1/context-compatibility-2026-11-08`.
Raportul versionat nu copiază fragmentele corpusului. Reproducerea cere sursele
locale originale și fișierul modelului; hash-urile absolute fixează această rulare.

Din checkout, cu `PYTHONPATH=src` și Python-ul proiectului:

```sh
# Pregătire fără inferență, într-un director nou:
python scripts/prepare_d1_compatibility.py \
  ../usage-comparison-2026-11-08 ../usage-evidence-2026-11-08/package NEW_RUN
# Numai pentru o nouă rulare autorizată; încarcă D1 și efectuează apelurile:
python scripts/run_d1_score_experiment.py NEW_RUN
# Replay offline al rulării existente; fără încărcare sau apeluri LLM:
python scripts/compare_d1_compatibility.py \
  ../context-compatibility-2026-11-08 NEW_REPORT
```

Nu se rerulează inferența pentru a regenera raportul. Artefactele brute trebuie
păstrate; checkpointurile incerte nu se șterg pentru a ascunde o încercare.
