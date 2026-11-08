# D1: POS observat, apoi apartenență deterministă

2026-11-08. TDD la interfețele CSV/HTTP/raport deja convenite. Fără audit în prompt,
fără modificări DB, scoruri, etichete sau corpus counts.

## Protocol înainte de inferență

- Aceleași321 contexte/166 forme; toate deciziile auditului incluse.321 apeluri
  secvențiale, câte o întrebare Choice, runtimeparallel1. Model/runtime identice
  cu piloturile existente. Refolosim grafia și sensul salvate; nu le reapelăm.
- Input exclusiv word/context: fără lexical, valid_pos, definiții, audit, frecvențe
  ori scoruri. Taxonomie fixă19 categorii: substantiv comun/propriu, adjectiv lexical/
  pronominal, pronume, articol, numeral, verb finit/infinitiv/participiu verbal/
  gerunziu/supin, adverb, prepoziție, conjuncție, interjecție, abreviere, altul, neclar.
  Categoria formei folosite, nu automat a lemei sau a întregii locuțiuni.
- Argmax nativ, egalitate→neclar. Eroare transport/schemă→oprire/checkpoint,
  niciodată substituită cu neclar. Fără prag ajustat după rezultate.
- Normalizare deterministă a POS-urilor sursă: prefixe lingvistice cunoscute,
  alternative păstrate. Etichete necunoscute/mixte pot face neclară o nepotrivire.
  Verb generic permite categoria verb finit/infinitiv; nu autorizează automat
  participiu/gerunziu/supin, și nu devine substantiv/adjectiv.
- `substantiv în locuțiuni adverbiale` rămâne substantiv. `plural: cartere` și
  `feminin: pagă` sunt paradigme, nu restricții impuse apariției. Păstrăm toate
  etichetele originale, per-sens number_restriction/grammar/form_relation și hash
  lexical. Nu unim restricții moștenite contradictorii într-o regulă globală.
- Rezultatul este **category_compatibility**, scope=pos_category_only,
  morphology_status=not_inferred. Categoria nu certifică genul, numărul, tranzitivitatea,
  sensul sau grafia. Aceasta este o verificare mai îngustă decât vechea întrebare POS.
- Candidatul exploratoriu înlocuiește numai vechiul verdict POS cu această
  apartenență de categorie și păstrează grafie/sens. Sensul are deja întrebarea
  despre aceeași utilizare/POS/restricții; nu pretindem că răspunsul validează sigur
  morfologia. Agregare neschimbată: orice incompatibil respinge; toate compatibile
  acceptă; restul neclar. Fără probabilitate comună inventată.

## Evaluare și limite

Comparație joint→axe anterioare→candidat nou, global și150/50: matrici, acceptări
utile recuperate/pierdute, respins→acceptat, eligibil→respins, neclar. Referința POS
`observed_pos` există numai pe153 contexte eligibile;168 sunt goale. Raportăm
suportul și acordul de categorie doar pentru referințele canonice neambigue;
restul separat, fără a transforma această selecție în acuratețe pe321.

Auditul este al asistentului, nu gold uman independent. Dataset deja inspectat;
experiment de dezvoltare. Nu solicităm evaluări noi. Nicio promovare automată;
mai puține respingeri nu sunt suficiente dacă apar acceptări greșite suplimentare.

## Pași

- [x] TDD proiecție context-only, normalizare/restricții, raport, ties/schema/resume.
- [x] Teste complete, revalidare cod istoric d8694d0/f3f1f08, înghețare și RAM.
- [x]321 apeluri, audit receipts/resurse/hash-uri, comparație și recomandare.

## Executat și decizie

- [x]1181teste,78skipped,479subtests; RuffPASS.20 teste suplimentare; regresii
  joint/axe și verificarea codului istoric păstrate.
- [x]321/321 cereri secvențiale, zero retries/eșecuri; max798tokeni; RAM21,51GiB
  înainte/min11,86GiB. Qwen descărcat2ori; D1 propriu descărcat;1398inputuri intacte.
- [x]Receipts verificate independent; replay offline identic byte-for-byte;
  [raport, exemple și reproducere](../research/2026-11-08-d1-observed-pos.md).

**Fără promovare.** Eligibile acceptate38→47, respinse101→56; respins→acceptat2→1,
nerezolvat→acceptat5→5. Îmbunătățirea agregată nu validează recunoașterea POS:
57/129=44,2% pe referințele clare, versus81/129 pentru constant noun (sanity check
post-hoc pe subset dominat de substantive). Other104/321. Lotul50 pierde5/5
acceptări eligibile și ajunge la0/12. Două acceptări maschează POS observat greșit
prin existența altei categorii permise (`nordic`,`idiot`).

**Pasul următor recomandat:** baseline POS românesc specializat pe aceleași date,
fără evaluări umane noi. Candidat verificat documentar: spaCy ro_core_news_sm;
compatibilitate și licență în raport. Nu a fost instalat/descărcat/rulat aici.
Fixăm versiune/hash/mediu izolat, offset exact și mapare explicită a categoriilor;
comparăm pe129 referințe clare și separat150/50. Nicio prezumție de performanță
pe forme rare și fragmente incomplete.

Leftovers: legarea POS-ului și sensului aceleiași apariții; gen/număr/tranzitivitate
neinferate; grafie/diacritice (otel/oțel încă acceptat o dată); corpus trunchiat;
referință selectată a asistentului, fără gold independent pe321. Scoruri/DB intacte.

## Continuare executată2026-11-09

Baseline-ul spaCy a fost implementat și rulat; recomandarea de instalare de mai
sus este istorică. [Plan și rezultate](2026-11-09-spacy-pos.md): POS112/129 vs57/129
D1, dar hibridul acceptă6 contexte respinse de audit vs1. Fără promovare semantică.
Următorul pas: aliniere per ocurență cu sens/restricții și diagnostic separat de
limbă/calitate, offline; nicio schimbare de scor sau DB.
