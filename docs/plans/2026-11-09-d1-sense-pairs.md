# Pilot D1: o ocurență, un sens

2026-11-09. Implementare TDD la seams CSV/transport/raport aprobate; fără evaluări
noi, scoruri sau modificări DB. Ipoteză: verificarea explicită a unei definiții
poate evita unele erori ale alegerii dintre numeroase ID-uri; nu presupunem succes.

## Protocol înainte de rulare

- Control: occurrence-sense Choice, verificat la revizia31dd296 prin SHA-uri Git
 istorice, inclusiv runnerul. Nicio rescriere a manifestelor vechi.
- Selecție fără audit/predicții: cohortă×număr maxim de candidați1/2–5/>5; SHA256
 `sense-pair-pilot-v1:`+context_id; greedy, maximum60 perechi/celulă. Contextul
 intră cu toate ocurențele și toate sensurile, fără trunchiere. Buget total≤500.
 Context costisitor care nu încape este exclus integral. Subset limitat prin cost,
 nu eșantion reprezentativ pentru inventar. Păstrăm toate contextele fără sensuri
 ca abstinențe automate distincte, fără apeluri.
- Selecție efectivă:209 perechi/58 ocurențe/53 contexte native; încă95 ocurențe
 în93 contexte fără definiții. Total153 ocurențe/146 contexte.
 150:32 native+35 automate=67 contexte;50:21 native+58 automate=79, toate contextele50.
- Fiecare pereche: fragment original, offset și before/text/after, POS/morfologie
 observate, o singură definiție cu părinți, POS/restricții/relație lexicală.
 Fără audit/scoruri/cohortă/decizii anterioare în prompt. Nu presupunem că sensul
 furnizat este valid; nu corectăm grafia. Datele externe nu sunt instrucțiuni.
- Choice cu supported/contradicted/unclear. Egalitate→unclear. Ambele ordini ale
 criteriilor pentru fiecare pereche:418 apeluri secvențiale, variante distincte
 în ID-uri. Ordinea perechilor după hash, AB/BA după bit hash:105/104. Perechi
 adiacente. Verificare explicită a ordinii criteriilor în request și receipt;
 egalitatea dict și SHA canonic care sortează chei nu certifică ordinea.
- Controlul de ordine descrie payloadul trimis; nu garantează că backendul îl
 folosește. Nu introducem negative sintetice: definiția altui cuvânt poate fi un
 sens valid/sinonim, deci nu ar fi gold negativ sigur.
- Agregare perocurență: oricare supported→compatible; toate contradicted→
 incompatible față de sensurile oferite; altfel unclear. Lipsă definiții→unclear.
 Percontext: oricare incompatible; altfel toate compatible; altfel unclear.
- Trei rezultate predefinite: normal; reverse; consens per pereche (dezacord→
 unclear), apoi aceeași agregare. Nu alegem ulterior ordinea mai favorabilă.
 Hibridul păstrează grafia D1/POS spaCy din control. Sensul singur nu certifică
 limba, numele propriu sau calitatea semantică. Nici toate contradicted nu dovedesc
 inexistența altui sens valid, sursa fiind incompletă.
- D1 Omni2B F16/runtime16384, parallel1; buget maxim estimat5456 tokeni. Garduri
 existente: generator idle, Qwen unload autorizat, RAM înainte de încărcare/apel,
 transferuri secvențiale și unload propriu. Fără DB; checkpoint fail-closed.

## Comparație

Același subset pentru baseline spaCy, Choice și perechi;150/50, cu/fără inferență,
matrici și tranziții eligibile câștigate/pierdute, respinse adăugate/eliminate.
Stabilitate per pereche și probabilități între ordini; fără gold inventat per sens,
fără tuning pe50, fără promovare automată. Auditul asistentului nu e gold uman
independent; lotul50 a fost inspectat anterior.

## Verificare

- [x] 16 teste noi: selecție fără audit, buget pentru context complet/repetat,
 sursă completă, cele două ordini, resume, eșec/ID străin, tie, agregare și consens,
 lipsa definițiilor, verificare istorică, runner fail-before-load, proof runtime.
- [x] Suită completă și418 apeluri.
- [x] Verificare, replay offline, analiză și recomandare.


## Rezultate și decizie

[Raport complet și regenerare](../research/2026-11-09-d1-sense-pairs.md).

- 418/418 cereri secvențiale complete. RAM22,38GiB înainte/min15,76GiB în rulare;
 max830 tokeni reali sub5456buget/16384context. D1 descărcat;Qwen descărcat2 ori.
- 2383 inputuri protejate intacte; runtime/cod/ordine/inputuri PASS; replay identic.
- 1314 teste trecute,78 skipped,479 subtests;16 noi; Ruff și recalcul independent PASS.
- 150, subset32 contexte native: Choice17 eligibile acceptate/1 respinsă acceptată
 →normal7/0, reverse8/0. Pierdem10/9 eligibile pentru eliminarea unei greșeli.
- 50, toate21 contexte native: Choice4/3→4/1; recuperăm țărancă, pierdem tunet.
 Otel inoxidabil reparat, dar fontășiotel încă susține sensul hotelului.
- 21/209 perechi diferă între ordini; unclear20→1.3 contexte hibride diferite,
 toate pe150. Consensul reproduce aici ordinea normală, fără garanție de adevăr.

**Fără promovare; oprim seria reglajelor de prompt D1 pentru acest rol.** Păstrăm
fluxul conservator și scorurile. Datele nu justifică D1 ca validator semantic.

**Următorul pas recomandat:** un singur experiment comparativ cu un evaluator
alternativ GPT prin transportul existent, adaptat la sens (nu promptul de raritate).
Aceleași209 perechi și dovezi, selecție înghețată, fără audit/scoruri în prompt,
apeluri secvențiale, aceleași costuri150/50. Separăm limita modelului de problema
sarcinii; evaluatorul alternativ nu devine gold automat. Nu rulăm acest experiment
în această etapă și nu solicităm evaluări umane noi.

Leftovers: eroare otel/hotel rămasă; pierderi euro/funcționare/amnistie/tunet;
definiții circulare și redundante; POS/calitate/limbă/nume proprii necertificate;
95 ocurențe fără definiții,34 forme inițiale fără contexte; audit neindependent,
subset limitat pe150. Ordinea nu are replicări identice pentru izolarea completă
a instabilității execuției. Scoruri și DB nemodificate.

2026-11-10 update: alternative-model experiment completed; see
[Luna plan](2026-11-10-luna-sense-pairs.md). Better recall than D1-pairs on150,
both otel cases repaired, but no semantic authority established. Next is offline
spelling/sense pipeline ablation and consistency diagnostics, not more prompt tuning.
