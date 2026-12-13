# Diagnostic offline al alegerilor de sens

2026-11-09. Următorul pas al pilotului occurrence-sense; fără LLM, evaluări noi,
scoruri sau modificări DB. Seams CSV/raport aprobate anterior; TDD Matt Pocock.

## Protocol fix

- Revalidare runtime și replay strict al celor335 ocurențe/240 răspunsuri native,
 95 abstinențe automate. Fără reluarea modelului. Raport pe321 contexte,166 forme;
 loturi150/50 separate. Audit existent al asistentului, nu gold per sens.
- Probabilitate maximă, a doua probabilitate, marjă, probabilitatea răspunsului
 decodat și masa însumată a opțiunilor-sens. Niciuna nu este P(sens corect).
 În egalitate, răspunsul decodat poate fi unclear fără probabilitate maximă.
 Lipsa definițiilor→valori lipsă, nu zero. Diferențe zecimale pentru limite exacte.
- Legare sens ales prin occurrence_id + index + SHA; POS/număr din legătura
 existentă, POS observat la aceeași ocurență. POS unclear distinct de mismatch;
 number_status separat, nu veto. Nu combinăm restricții ale unor sensuri diferite.
- Distribuții descriptive: candidați0/1/2–5/>5; probabilități[0,.25,.5,.75,1];
 marje[0,.05,.1,.2,1]. Intervale închise la stânga, ultimul închis la dreapta.
 Agregare contextuală: maximum candidați, minimum probabilitate/marjă dintre
 ocurențele native; orice mismatch al unui sens selectat. Nu pretindem posterior
 comun per context; fragmentele sunt corelate în interiorul aceleiași forme.
- Patru probe fixe de abstinență, exclusiv asupra acceptărilor hibridului actual:
 mismatch POS selectat; top probability<.5; margin<.1; reuniunea celor trei.
 Acțiune compatible→unclear. Fără promovarea respingerilor/abstinențelor.
 Valoarea egală cu pragul rămâne acceptată. Nicio alegere de prag după rezultate.
- Raport: păstrate, eligibile pierdute, respinse/nerezolvate eliminate separat,
 matrici pe toate contextele și distribuții; denominator0→rată null.
 Probe exploratorii pe date inspectate anterior, nu calibrare/validare independentă.
- CSV-uri explicite, provenance și replay identic; artefactele pilotului originale
 rămân intacte. Fără politică de producție nouă, fără upload.

## Verificare și rezultat

- [x] Implementare TDD:15 teste CSV/CLI, fără mock-uri interne.
- [x] Suită completă, rulare offline și replay.
- [x] Analiză150/50, limite și recomandarea următoare.


## Rezultat și decizie

[Raport complet](../research/2026-11-09-d1-sense-diagnostic.md).

|Lot / probă|Păstrate|Eligibile pierdute|Respinse eliminate|Nerezolvate eliminate|
|---|---:|---:|---:|---:|
|150 POS|78/85|6|1|0|
|150 p<.5|30/85|48|4|3|
|150 marjă<.1|63/85|18|4|0|
|150 reuniune|30/85|48|4|3|
|50 POS|7/7|0|0|0|
|50 p<.5|4/7|2|1|0|
|50 marjă<.1|5/7|2|0|0|
|50 reuniune|4/7|2|1|0|

Nicio promovare. Otel/hotel×2 trece toate condițiile; probabilități.521/.640,
marje.196/.449. Numărul candidaților este asociat cu p/marjă, nu cauză demonstrată:
pe150 mediana p scade.544→.390→.273 pentru1/2–5/>5 sensuri.16 mismatch-uri POS,
dar numai7 afectează acceptările, eliminând dorian și pierzând6 eligibile.

1298 teste trecute,78 skipped,479 subtests;15 teste noi, Ruff PASS. Recalcul
independent identic; toate artefactele replay byte-identice. Guard offline activ,
zero LLM/DB; scoruri și inputuri originale intacte.

**Următorul pas:** pilot D1 contrastiv ocurență–un sens, susținut/contrazis/neclar,
subset determinist limitat prin cohortă și număr de sensuri, nu prin etichetele
sau erorile auditului. Comparăm aceeași selecție cu Choice salvat. Păstrăm toate
sensurile per ocurență și declarăm bugetul înainte (exhaustiv2019 perechi).
Controale mecanice de consistență separate de audit; fără tuning pe50 sau gold
inventat. Grafie, limbă/nume proprii și calitate semantică rămân distincte.

Leftovers: validare semantică a perechii,95 ocurențe fără definiții,34 forme fără
contexte, referință neindependentă, acoperire redusă pe50, calibrare nevalidată.
Nicio sarcină umană nouă. Experimentul D1 viitor nu este rulat în această etapă.

## Continuare realizată — 2026-11-09

[Pilotul individual ocurență–sens](2026-11-09-d1-sense-pairs.md):209 perechi,
418 apeluri cu ambele ordini, selecție fără audit. Pe150 pierde9–10 acceptări
eligibile pentru o greșeală eliminată; pe50 câștig/pierdere eligibilă1/1 și două
greșeli eliminate. Una dintre confuziile otel/hotel persistă.21 perechi sensibile
între ordini. Fără promovare; următorul pas recomandat este o comparație cu un
evaluator alternativ pe perechile înghețate, nu alte praguri/prompturi D1.
