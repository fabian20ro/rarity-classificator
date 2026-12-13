# Diagnostic offline: probabilități, candidați și POS selectat

2026-11-09. **Pragurile simple nu justifică promovarea.** Pe150 retrag câteva
acceptări greșite cu pierderi mari de contexte eligibile; pe50 pierd contexte
eligibile și păstrează confuzia otel/hotel. Următorul experiment recomandat:
verificarea explicită a fiecărei relații ocurență–definiție, nu un prag global.

[Plan](../plans/2026-11-09-d1-sense-diagnostic.md),
[contexte și simulări](2026-11-09-d1-sense-diagnostic/contexts.csv),
[ocurențe și distribuții](2026-11-09-d1-sense-diagnostic/occurrences.csv),
[raport complet](2026-11-09-d1-sense-diagnostic/report.json),
[probe fixe](2026-11-09-d1-sense-diagnostic/policy.json).

## Contract și limite

Reutilizate exclusiv artefactele pilotului:335 ocurențe,240 răspunsuri native,
95 abstinențe fără definiții.321 contexte/166 forme:242/125 pe150,79/41 pe50.
Nu au existat apeluri LLM, încărcări de model, evaluări noi sau operații DB.
Scorurile umane și toate artefactele originale sunt păstrate.

Controlul acestei etape este **hibridul experimental din pilotul de sens**, nu
baseline-ul wordfreq și nici controlul mai vechi spaCy + D1. Are85 contexte
acceptate pe150 (76 eligibile,5 respinse în audit,4 nerezolvate) și7 pe50 (4/3/0).
Comparația cu baseline-ul anterior rămâne în raportul pilotului; acesta nu a fost
promovat între etape.

Auditul contextual al asistentului rămâne referința; nu există gold independent
pentru sensul ales. Lotul50 este control inspectat repetat, nu test neatins.
Contextele aceleiași forme sunt corelate; nu raportăm335 exemple independente.

Probabilitățile native sunt păstrate ca indicatori necalibrați. Masa opțiunilor
S1..SN însumată nu este probabilitatea că sensul este corect. Pentru egalități,
răspunsul decodat poate fi unclear fără probabilitate maximă; exportăm separat
probabilitatea maximă și probabilitatea răspunsului decodat. Fără definiții:
valori lipsă, nu zero. POS ales este legat prin ID ocurență/index/hash de sensul
sursă; `unclear` POS este distinct de mismatch. Numărul rămâne diagnostic separat.

## Costul probelor fixe

Patru simulări, fără optimizare sau alegere de prag după rezultate. Numai
acceptările controlului pot deveni neclare: POS selectat mismatch; probabilitate
maximă<0,5; marjă top1–top2<0,1; reuniunea celor trei. Pentru mai multe ocurențe:
minimum probabilitate/marjă și orice mismatch, costul numărat o singură dată per
context. Valorile egale cu pragul rămân acceptate. Nu promovăm respingeri sau
abstinențe și nu modificăm scorurile de raritate.

|Lot / probă|Acceptări păstrate|Eligibile pierdute|Acceptări respinse eliminate|Nerezolvate eliminate|
|---|---:|---:|---:|---:|
|150 POS|78/85|6|1|0|
|150 p<0,5|30/85|48|4|3|
|150 marjă<0,1|63/85|18|4|0|
|150 reuniune|30/85|48|4|3|
|50 POS|7/7|0|0|0|
|50 p<0,5|4/7|2|1|0|
|50 marjă<0,1|5/7|2|0|0|
|50 reuniune|4/7|2|1|0|

Pe150, pragul0,5 pierde48/76=63,2% dintre acceptările eligibile pentru a elimina
4/5 dintre cele respinse. Marja pierde18/76=23,7% pentru aceleași4 respinse.
Fracția confirmată eligibilă printre acceptările păstrate crește89,4%→93,3%
cu p și→92,1% cu marjă, însă prin reducerea acoperirii. Numitorul acestei fracții
include și referințele nerezolvate; nu este precizie pe un subset de gold decisiv.

Pe50, p pierde2/4 eligibile și elimină1/3 respinse; fracția eligibilă scade57,1%
→50%. Marja pierde aceleași2 eligibile fără nicio greșeală eliminată:57,1%→40%.
Reuniunea coincide cu pragul p în aceste date; nu este identitate generală.
Nicio rată fără numitor nu este înlocuită cu zero: raportul păstrează null.

## Numărul de candidați și distribuțiile

Descriere a tuturor ocurențelor native, indiferent de opțiunea câștigătoare:

|Lot / candidați|Ocurențe|Mediană probabilitate maximă|Mediană marjă|
|---|---:|---:|---:|
|150 /1|15|0,544|0,281|
|150 /2–5|87|0,390|0,132|
|150 />5|116|0,273|0,055|
|50 /1|7|0,466|0,178|
|50 /2–5|11|0,337|0,105|
|50 />5|4|0,305|0,048|

Pe150,44/46 răspunsuri native none_supported apar în grupa>5 candidați.
Distribuția este asociată cu dimensiunea listei, dar formele și dificultatea diferă;
**nu este demonstrat un efect cauzal al numărului de sensuri**. Definițiile
redundante pot fragmenta voturile; această ipoteză necesită un experiment controlat.
Pragul unic0,5 compară distribuții peste liste diferite și elimină multe utilizări
eligibile. Nici existența unui singur candidat nu garantează corectitudinea.

La nivel contextual, minimum top-probability nu este un posterior comun și poate
privi none_supported/unclear. Numai în subsetul acceptat de hibrid toate ocurențele
au un sens selectat; aici minimum top-probability coincide cu minimum probabilitate
a sensului ales. CSV-urile și raportul separă ambele niveluri.

## POS selectat și cazuri concrete

Din131 sensuri selectate:113 match,16 mismatch,2 unclear. Din16 mismatch:
14 pe150,2 pe50. Număr:127 fără restricție explicită,4 potrivite, zero contradicții.
Cele204 ocurențe fără sens selectat nu primesc POS inventat.

Numai7 mismatch-uri POS afectează acceptări ale controlului. Filtrul elimină
**dorian** din numele Dorian Micu, dar pierde6 eligibile: plastic, uimitor, idiot,
lansat, numărat, ulterior. Conversiunile și erorile spaCy/ale sensului pot produce
același semnal; mismatch-ul nu este o nouă adjudecare semantică. Cele2 mismatch-uri
pe50 sunt la căldicel, deja neacceptat; filtrul nu schimbă nimic pe50.

Probabilitate și marjă elimină aceleași4 acceptări respinse pe150: caz, acoperire,
dorian, roman. Pe50, p elimină rănire; marja nu elimină nicio acceptare respinsă.
Ambele pierd tunet și un context țărancă. Nu introducem reguli per cuvânt.

Greșeli rămase după toate cele trei condiții:

|Formă / context|Lot|Probabilitate maximă|Marjă|
|---|---:|---:|---:|
|otel: oțel inoxidabil, sens selectat hotel|50|0,521|0,196|
|otel: fontă și oțel, sens selectat hotel|50|0,640|0,449|
|sexual: respins în auditul existent|150|0,502|0,263|

Probabilitatea aparent mare nu rezolvă nepotrivirea semantică. Cazurile otel au
un singur candidat hotel și POS compatibil; nicio condiție testată nu detectează
relația greșită dintre fragment și definiție.

## Recomandarea următoare

Păstrăm baseline-ul operațional și pilotul doar ca dovezi. **Fără prag nou, veto
POS sau promovare a hibridului.** Nu continuăm căutarea unor praguri câștigătoare
pe același lot50.

Următorul experiment D1: întrebare explicită pentru **o ocurență și o definiție**,
cu trei răspunsuri fixe — susținut, contrazis, neclar. Definiția-părinte, POS-ul,
restricțiile și grafia exactă rămân în dovezi; nu primește scoruri sau audit.
Comparăm cu Choice actual pentru a separa verificarea semantică de concurența
între numeroase ID-uri. Nu presupunem că forma mai simplă va funcționa: otel arată
că și un singur candidat poate fi acceptat greșit.

Protocol înainte de rulare: selecție deterministă limitată după cohortă și număr
de sensuri, fără alegerea exemplelor după eroare; aceeași selecție pentru control
și variantă, fără truncarea sensurilor per ocurență. Controale de ordine și
contraste semantice construite mecanic, raportate ca teste de consistență distincte
de gold natural. O rulare exhaustivă pe pachet ar avea2019 perechi ocurență–sens;
un pilot limitat trebuie să declare explicit subsetul și costul înainte de apeluri.

Nici toate răspunsurile contrazis nu demonstrează inexistența unui sens valid în
română, fiindcă sursa este incompletă. Calitatea semantică, limba și statutul de
nume propriu rămân probleme separate. Completarea celor95 ocurențe fără definiții
este alt fir de lucru; nu o folosim pentru a masca erorile cu definiție prezentă.
Nu s-a executat acest experiment viitor și nu sunt necesare evaluări umane noi.

## Verificare și regenerare

- 15 teste noi;1298 passed,78 skipped,479 subtests; Ruff PASS.
- Teste CSV/CLI: marje și limite exacte, tie vs unclear, lipsuri, sensul al doilea,
  POS neclar, multiple ocurențe/cost unic, provenance alterată, HTTP interzis,
  replay identic, overwrite refuzat și verificarea receipt-urilor runtime.
- Rulare și replay cu guard offline care interzice rețeaua/DB. Replay byte-identic
  pentru CSV-uri, raport, policy și dovada runtime. Inputurile pilotului intacte.
- Recalcul independent al celor patru simulări150/50: aceleași numere.
- Rularea originală a D1 este revalidată, nu repetată. `run-verification.json`
  descrie resursele pilotului trecut; nu o nouă încărcare sau noi apeluri.

Din checkout, cu mediul Python existent:

```sh
PYTHONPATH=src /Users/fabian/git/word-rarity-classifier/build/d1/exact-form-code/.venv/bin/python \
  scripts/diagnose_d1_sense.py \
  /Users/fabian/git/word-rarity-classifier/build/d1/occurrence-sense-2026-11-09 \
  /Users/fabian/git/word-rarity-classifier/build/d1/sense-diagnostic-NEW
```

Output nou obligatoriu. Verificatorul solicită codul istoric înghețat al pilotului;
folosiți revizia acestei etape pentru replay dacă implementarea evoluează.
