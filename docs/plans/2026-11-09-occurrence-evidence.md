# Ocurențe spaCy, sensuri și verificări separate

2026-11-09. TDD la interfețele CSV existente. Fără evaluări noi, LLM, spaCy rerun,
scoruri sau modificări DB. Protocol fixat înainte de rularea pe datele existente.

## Intrări și limite

- Aceleași321 contexte /166 forme;242 contexte din150,79 din50. Ocurențele native
  spaCy sunt reutilizate din comparația înghețată. Auditul doar la raportare.
- Interfața1: contexte + lexical + observații native → links.csv, occurrences.csv,
  receipts pentru detectorul local, manifest/hash-uri. Fiecare sens local este
  legat de fiecare ocurență prin context_id/offset, index/hash sens și hash lexical.
- Interfața2: pachet + controlul spaCy/D1 înghețat → comparație150/50 și raport.
  Nu extindem scorerul sau transportul LLM. Nu recalculăm frecvențe/rarități.

## Reguli înghețate

1. POS per sens cu normalizarea existentă, nu reuniune globală. Mismatch exclude
   candidatul morfosintactic; necunoscut rămâne neclar. Nicio confirmare semantică.
2. Numai `number_restriction` explicit se compară cu Number=Sing/Plur. Morfologie
   absentă/multiplă → neclar. `grammar`/etichetele de paradigmă nu devin restricții
   globale. Gen, reflexivitate, tranzitivitate, registru și relația formei rămân
   păstrate și neverificate. Neutrul românesc nu este simplu UD Gender=Neut.
3. Toate ocurențele și toate sensurile păstrate; fără prima ocurență aleasă arbitrar.
   Token nealiniat → legătură neclară, niciodată POS inventat. Fără sensuri locale →
   zero candidați, nu dovadă că sensul nu există. `semantic_status=unverified`.
4. Limbă: langid1.1.6,97 limbi implicite, scoruri brute, fără recalibrare/listă
   de limbi ajustată. Model statistic local, nu LLM. Segmentul țintă delimitat de
   `.?!;`/newline, separat întregul fragment; text păstrat. Minimum5 secvențe
   alfabetice și30 litere pentru semnal; sub prag→insufficient_text. Egalitate
   între primele scoruri→ambiguous_model. Top non-ro→non_ro_signal; nu certitudine.
   Dezacord segment/fragment păstrat explicit; semnalul local poate cere abstinență.
5. Calitate de suprafață: țintă în URL/domeniu; segment sub3 secvențe alfabetice;
   4 tokeni alfabetici consecutivi identici; markup; replacement/control chars;
   fracție litere<0,5 la minimum20 caractere nealbe. Indicii generice, nu excepții
   pentru formele/auditurile cunoscute. Absența lor nu dovedește coerența semantică:
   `semantic_quality=unverified`, niciodată good/valid automat.
6. Ablations: control; binding-only; language-only; quality-only; combined.
   Numai acceptări istorice pot deveni neclare. Binding cere minimum1 candidat
   morfosintactic la fiecare ocurență; limbă blochează numai non_ro_signal;
   calitate blochează numai surface_risk. Combined este reuniunea motivelor.
   Nicio acceptare nouă, niciun verdict nou de incompatibilitate.

## Evaluare

Matrici150/50; acceptări eligibile pierdute, respingeri/nerezolvate acceptate
eliminate. Raport separat de legături POS/număr, lipsuri de sens, gramatică
neverificată, limbă și calitate. Referință a asistentului, selectată; fără gold
independent per axă sau sens. Îmbunătățirea raportului prin abstinență nu înseamnă
rezolvarea sensului, iar o singură variantă câștigătoare nu devine politică.

## Verificare

- [x] TDD33 teste suplimentare: sensuri distincte, restricții, multiple ocurențe,
  limbă mixtă/scurtă, calitate, hash-uri/offseturi, eșec separat și replay,
  invarianta față de audit, raport paired fără promovare.
- [x] Suite1260 passed,78 skipped,479 subtests; Ruff PASS.
- [x] Rulare offline, replay identic,2089 inputuri intacte și audit independent.

## Rezultate și decizie

[Raport și regenerare](../research/2026-11-09-occurrence-evidence.md).

- 335 ocurențe,2019 legături:1194 candidate,776 excluse structural,49 neclare.
- 21 verificări de număr, toate compatibile;9 sensuri distincte, zero contradicții.
 Binding nu schimbă acceptările;93 ocurențe fără sensuri locale rămân explicite.
- Limbă:300 ro,13 non-ro,22 insuficiente. Filtrul retrage flanc, dar pierde
  versant/cioareci/implementa; toate modificările pe150.
- Calitate:9 ocurențe cu risc de suprafață. Numai zirconiu, referință nerezolvată,
  pierde acceptarea; incoerența semantică rămâne neverificată.
- Combinat150: acceptări eligibile66→63, respinse3→2, nerezolvate4→3.
  Lot50 neschimbat:5/3/0. Global71→68 eligibile;6→5 respinse;4→3 nerezolvate.

**Fără promovare.** Păstrăm legăturile ca infrastructură de dovezi, nu ca sensuri
confirmate. Nu ajustăm pragurile după rezultate și nu introducem reguli per cuvânt.

**Următorul pas recomandat:** pilot separat de verificare semantică cu ocurența
exactă și candidații locali, răspuns candidat/nesusținut/neclar; calitatea semantică
separată. Eventuale apeluri D1 numai într-o cerere viitoare explicită; nu aici.
Refolosim321 contexte și raportare150/50, fără evaluări noi sau audit în input.

Leftovers: dezambiguizare de sens; grafie otel/oțel; incoerență semantică;
restricții dincolo de numărul explicit; detector de limbă nesigur pe fragmente;
spaCy imperfect;93 ocurențe fără sensuri locale, audit selectat fără gold per axă.
Scoruri, baseline de raritate, frecvențe și DB intacte.

## Continuare implementată — 2026-11-09

[Pilotul semantic pe ocurențe](2026-11-09-d1-occurrence-sense.md) a fost autorizat
și rulat ulterior:240 cereri,95 abstinențe automate; comparație150/50. Câștig net
pe150, regresie pe50 și mai multe acceptări greșite; fără promovare. Recomandarea
anterioară de pilot este îndeplinită. Următorul pas: diagnostic offline al
candidaților/distribuțiilor și al POS-ului sensului ales, apoi eventual verificare
contrastivă per sens. Scoruri și DB intacte.
