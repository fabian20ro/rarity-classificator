# D1: grafie, POS și sens separat

2026-11-08. Continuarea pilotului semantic321; aceleași interfețe CSV/HTTP/raport,
TDD, fără etichete de audit în prompt sau modificări DB.

## Înghețare înainte de rulare

- Aceleași321 contexte/166 forme. Proiecția state trebuie să coincidă exact cu
  fiecare receipt al pilotului joint din2026-11-08. Auditul și scorurile intacte.
- Trei treceri fixe: spelling, pos, sense;321 apeluri fiecare,963 total. O singură
  întrebare Choice/cerere, apeluri blocante secvențiale; runtimeparallel1.
  Nu grupăm întrebările pentru evaluare paralelă.
- Fiecare axă folosește compatible/incompatible/unclear, semantic da/nu/neclar.
  Grafie: forma exactă, diacritice, nume/acronime vs utilizare lexicală; lipsa
  definiției nu împiedică identificarea unei contradicții. POS: rolul sintactic
  vs lista și restricțiile furnizate; lipsurile sensurilor nu decid această axă.
  Sens: susținere de o definiție cu POS-ul aceleiași utilizări; fără combinarea
  sensului unei lecturi cu POS-ul alteia. Coerența fragmentului inclusă aici.
- Toate sensurile/POS/restricțiile originale păstrate. Fără scoruri, frecvențe,
  decision, review_decision, reason, observed_pos, exclusion sau exemple divergente.
  Fără întrebări ulterioare condiționate de răspunsurile axelor precedente.
- Decoder per axă: argmax; egalitate → neclar. Agregare fixă: orice incompatibil
  → incompatibil; toate compatibile → compatibil; altfel neclar. Eroarea tehnică
  oprește campania; nu devine neclar. Nu inventăm probabilitate agregată.
- Model/runtime/RAM/lifecycle și buget context ca pilotul anterior; întrebări,
  cod și surse înghețate înaintea încărcării. D1 propriu descărcat la sfârșit.
  Generator activ → așteptare; Qwen Splash poate fi descărcat conform acordului.
- Vechiul protocol rămâne intact. Verificăm codul istoric prin digesturile bloburilor
  commitului explicit f3f1f08; codul nou al comparației este înregistrat separat.

## Comparație predeclarată

Matrice3×3 global/150/50; abținere, acceptări confirmate/recall, respins→acceptat,
nerezolvat→acceptat și eligibil→respins. Perechi pe context_id: eligibile acceptate
recuperate/pierdute; acceptări ale respingerilor și nerezolvatelor adăugate/eliminate.
Distribuțiile celor trei axe și tiparele deciziilor explică agregarea, dar nu avem
etichete gold independente per axă. Lipsuri definiții/POS separat.

Reducerea abținerii nu demonstrează îmbunătățire dacă produce mai multe acceptări
greșite sau respingeri ale contextelor eligibile. Fără praguri ajustate după rezultat.
Setul este deja inspectat și folosit la dezvoltare; auditul anterior al asistentului
nu reprezintă validare umană independentă. Nicio promovare automată/counturi rescrise.

## Pași

- [x] Teste proiecție identică, întrebări diferite, agregare, reluare și controljoint.
- [x] Verificare offline a pilotului anterior din codul original f3f1f08.
- [x] Teste complete, înghețare, RAM,963 apeluri secvențiale.
- [x] Audit receipts/tokeni/resurse; raport comparativ și recomandare.

## Executat și rezultate

- [x]1161teste,78skipped,479subtests; RuffPASS.12 teste suplimentare; controljoint
  păstrat. Protecția model/weights/runtime divergent a fost adăugată red→green.
- [x]963/963 apeluri secvențiale, fără erori/retries; max6077tokeni<10442bound;
  RAM21,61GiB înainte/min9,40GiB. Qwen descărcat7ori; D1 propriu descărcat.
- [x]742 inputuri protejate intacte; native receipts verificate independent;
  toate rapoartele identice byte-for-byte la replay offline.
- [x][Raport și reproducere](../research/2026-11-08-d1-context-axes.md).

**Decizie:** nu promovăm. Neclar260→27, dar eligibil→respins2→101. Eligibile
acceptate40→38 (14câștigate,16pierdute); respins→acceptat4→2; nerezolvat→acceptat4→5.
Acord36,8%→42,4%, balanced agreement43,95%→42,96%; acordul global maschează regresia.

POS respinge92 eligibile, singura axă negativă în63cazuri. Grafia respinge37,
sensul2. Ambele contexte otel/oțel rămân compatibile pe toate axele, contrar
definiției hotel. Nu reglăm pragurile și nu eliminăm retrospectiv o axă.

**Următorul pas propus:** identificarea explicită a POS-ului observat dintr-un set
de categorii plus neclar, apoi comparație deterministă cu metadata normalizate.
Separăm recunoașterea din context de verificarea listei permise; păstrăm POS/surse/
restricții originale. Diagnostic limitat pe dovezile existente, fără audit în prompt
sau noi evaluări umane. Nu este încă implementat/rulat.

Leftovers: distincția grafie exactă/diacritice, compatibilitatea sensului, POS ambiguu
sau absent, corpusuri cu fragmente trunchiate; validare independentă pentru orice
acceptare/respingere automată. Scoruri/counturi/DB/upload rămân neschimbate.

### Continuare: POS observat,2026-11-08

[Pilotul POS observat](2026-11-08-d1-observed-pos.md) a fost implementat/rulat:
321 cereri word/context, apoi apartenență deterministă de categorie. Eligibile
acceptate38→47, respinse101→56, dar lotul50 ajunge la0/12 acceptări eligibile.
POS explicit57/129, sub constant noun81/129. Fără promovare; următorul baseline
propus este un tagger POS românesc dedicat, cu aceleași referințe și fără evaluări noi.
