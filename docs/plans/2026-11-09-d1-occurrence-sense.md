# Pilot D1: sensul ocurenței exacte

2026-11-09. Diagnostic de dezvoltare; fără evaluări noi, scoruri sau modificări DB.

## Protocol înainte de rezultate

- Aceleași321 contexte din loturile150/50:335 ocurențe,166 forme cu contexte.
  Restul34 forme nu primesc contexte inventate. Referința este auditul contextual
  existent al asistentului, nu gold uman independent sau etichete per sens.
- Toate sensurile locale pentru fiecare ocurență, inclusiv cele excluse de
  diagnosticul spaCy. POS automat rămâne indiciu, nu veto pentru candidați.
- 240 ocurențe cu sensuri →240 apeluri native Choice;95 fără definiții →neclar
  determinist, fără apel. Diferența față de93 `no_local_senses` anterioare:
  încă2 ocurențe elefant fără token aliniat și fără definiții.
- Stare: fragment original, grafie exactă, offset/before/text/after, POS/morfologie
  observate, definiții candidate cu propriul POS, restricții, definiții-părinte,
  relație lexicală și etichete de uz. Fără audit, scoruri, cohortă sau verdicte
  externe de limbă/calitate în prompt. Texte tratate ca date, nu instrucțiuni.
- ID-uri locale S1..SN; `none_supported` pentru sens contextual clar diferit de
  toți candidații; `unclear` pentru dovezi insuficiente. Absența din sursa
  incompletă nu dovedește absența sensului din limba română. Egalitate→neclar.
- Nicio trunchiere a candidaților. Buget conservator din tokenii controlului
  lexical cu aceeași sursă SHA + bytes ASCII pentru wrappers/întrebare +2048.
- Același D1 Omni2B și runtime16384, parallel1. Runner existent: generator idle,
  eliminare Qwen autorizată anterior, RAM înainte de încărcare și fiecare apel,
  jurnal de transferuri, checkpoint per ocurență, unload model propriu la final.
- Output: CSV alegeri/probabilități/ID sursă/hash; comparație separată sens și
  hibrid (grafie D1 istorică + POS spaCy + sens nou). Agregare contextuală:
  orice `none_supported`→incompatible; toate sensuri selectate→compatible;
  altfel unclear. Verdictul semantic nu certifică singur calitatea sau grafia.
- Toate321 contexte în raport, separat150/50 și subset cu/fără inferență;
  acceptări eligibile câștigate/pierdute, acceptări respinse adăugate/eliminate,
  matrici și abstinențe. Fără acuratețe inventată pentru ID-ul sensului.
- Nu alegem praguri sau prompturi după rezultatele50. Nicio promovare automată.

## Implementare și verificare

Seams CSV/transport/raport aprobate anterior. Skill TDD Matt Pocock; teste înainte
de implementare, fixtures externe și HTTP simulat; replay offline strict.

- [x] Collector, pregătire protocol, verificare resurse și integrare runner.
- [x] Teste: ID-uri stricte, offsets, toate sensurile, definiții-părinte, abținere,
  checkpoint/replay, eșec fail-closed, bugete, model/RAM/transfer/unload.
- [x] Suită completă offline.
- [x] Freeze protocol și rulare240 apeluri secvențiale.
- [x] Replay, comparație150/50, rezultate și recomandare.

## Rezultate și leftovers

[Raport complet și regenerare](../research/2026-11-09-d1-occurrence-sense.md).

- 240/240 apeluri complete secvențial;95 abstinențe automate,335 ocurențe.
- 150 hibrid: eligibile acceptate66→76 (+21/-11), respinse acceptate3→5 (+3/-1).
- 50 hibrid: eligibile5→4 (țărancă), respinse3→3. Global71→80 eligibile,6→8 respinse.
- Sens singur:99 eligibile acceptate,18 respinse acceptate; nu este gate complet.
- Flanc francez corect respins; otel/oțel rămâne greșit; dorian/roman nume proprii
 și acoperire incoerent adaugă erori. Tanc/semn/la au sensurile necesare în input,
 dar unele ocurențe primesc none_supported. Nu explicăm toate erorile prin surse.
- RAM21,28GiB înainte/min13,29GiB în rulare; max6712 tokeni <13435 buget <16384.
 Qwen descărcat3 ori. D1 descărcat la final;2034 surse protejate intacte.
- 23 teste noi;1283 passed,78 skipped,479 subtests; Ruff și replay identic PASS.
 Review independent al contractului și recalcul independent150/50.

**Fără promovare.** Scorurile umane, baseline-ul de raritate și DB intacte.

**Următorul pas imediat:** diagnostic offline al distribuțiilor salvate după
număr de candidați, probabilitate/marjă și POS selectat vs observat. POS permis
global nu garantează POS-ul sensului ales. Raportăm costurile150/50, fără veto
nou sau praguri ajustate pe50.

**Următorul experiment D1 recomandat:** pilot contrastiv ocurență + un sens, cu
susținut/contrazis/neclar și agregare deterministă, față de Choice actual.
Protocol/controale de ordine înghețate înainte; selecție după număr de candidați,
nu după audit, fără reguli per cuvânt. Toate sensurile eligibile, fără veto POS.
Raportăm consistența controalelor separat de acordul cu auditul contextual;
nu inventăm gold per sens și nu cerem evaluări noi. Pilotul viitor cere o nouă
cerere de rulare; nu a fost executat aici.

Leftovers:95 ocurențe fără definiții (59 pe50),34 forme fără contexte; grafie
și nume proprii; calitate semantică; restricții necertificate; competiția între
candidați; selecție/abstinență necalibrată; referință asistată neindependentă.
Lotul50 este control raportat separat, nu holdout neatins. Nicio aplicare scoruri.

## Continuare offline finalizată — 2026-11-09

[Diagnosticul distribuțiilor/POS](2026-11-09-d1-sense-diagnostic.md) confirmă
costuri mari:150 p<.5 pierde48 eligibile pentru4 acceptări respinse eliminate;
marjă<.1 pierde18 pentru4. Pe50 pierde2 eligibile pentru1, respectiv0 greșeli
eliminate. POS retrage dorian, dar pierde6 eligibile. Otel/hotel×2 rămâne acceptat
prin toate probele. Fără prag nou/promovare; pasul offline de mai sus este încheiat.
Următoarea ipoteză: verificare explicită individuală ocurență–definiție.
