# GPT Luna low: aceleași perechi ocurență–sens

2026-11-10. Comparație cerută pe209 perechi înghețate din pilotul D1; fără
scoruri/audit în prompt, fără evaluări umane noi sau modificări DB.

## Contract fix

- `gpt-6-luna`, efort `low`, prin Codex CLI0.167.0; identitate configurată,
  nu atestare a modelului servit de provider. Nicio încărcare D1/Qwen.
- Exact209 variante `normal` din `sense-pairs-2026-11-09/frozen-requests.json`;
  stare, întrebare, definiții, grafie, POS, restricții și ordinea criteriilor intacte.
- Sesiune efemeră/pereche, apeluri secvențiale, cwd gol în afara proiectului,
  environment allowlist. Fără conversația proiectului, scoruri sau audit.
- Răspuns strict `{label: supported|contradicted|unclear}`. Fără probabilități
  inventate. Oprire la tools, stderr, răspuns invalid sau transport eșuat;
  checkpoint înaintea apelului, reluare doar după verificarea receiptului.
- Agregare identică D1: orice sens susținut confirmă ocurența; toate contrazise
  resping numai sensurile oferite; altfel neclar. Context: orice ocurență
  incompatibilă respinge; toate compatibile acceptă; altfel neclar.
- Aceleași grafie D1 și POS spaCy în hibrid. Nu schimbăm scorerul rarității.

## Analiză prestabilită

Separat150/50;53 contexte cu inferență (32/21),93 contexte fără definiții.
Toate153 ocurențe/146 contexte rămân în raport;95 ocurențe fără definiții sunt
neclare automat. Acord per pereche cu D1 normal/reverse/consensus; eligibile
câștigate/pierdute, respinse/neclare acceptate; comparație și cu Choice-list.

Auditul contextual existent al asistentului nu este gold independent pentru
fiecare sens. Lotul50 a fost inspectat repetat. Fără tuning pe rezultate, etichete
noi sau promovare automată. Acordul GPT–D1 nu este acuratețe.

## Verificare

- [x] TDD pe seams CSV/transport/raport deja aprobate.
- [x] Parserul nativ comun păstrează vechiul contract pentru raritate.
- [x] Teste pentru lipsă/duplicat/ordine/audit în input, schema răspunsului,
  eșec fără retry implicit, sesiune reutilizată, integritate CSV/receipts,
  timestampuri invalide, sensuri/ocurențe multiple și contexte fără definiții.
- [x] Suită offline:1329 passed,78 skipped,479 subtests; Ruff PASS.
- [x] Colectare completă, verificare nativă și replay identic.
- [x] Rezultate, cazuri importante și recomandare.

Artefacte locale: `build/d1/luna-sense-pairs-2026-11-10/`. Prompt/config/schema,
catalog de model, assembled-context de preflight, protocol și grilă înghețată,
procese native, CSV și jurnal explicit de recuperare. Textele lexicale și
răspunsurile brute rămân locale; publicăm comparația și proveniența.

## Finalizare și recomandare

[Raport și artefacte](../research/2026-11-10-luna-sense-pairs.md).
209/209 perechi complete;210 tentative client, un timeout arhivat fără răspuns final
și o reluare explicită identică. Zero tools observate;2383 inputuri protejate intacte;
verificare istorică D1 și două comparații offline identice.1329 teste trecute,
78 skipped,479 subtests; Ruff PASS.

Hibrid150: D1normal7 eligibile/0 respinse acceptate→Luna14/1; +8/-1 eligibile.
Hibrid50:4/1→4/0; recuperează tunet, pierde urni, repară al doilea otel.
Choice-list rămâne17/1 pe150: Luna nu domină toate formulările D1.
Sensul Luna singur acceptă19/23 și10/12 eligibile, dar grafia/POS reduc la14/4.
Sexual evidențiază diferența sens/calitate. Țărancă rămâne acceptată prin definiție
circulară și sub-sens scriitoare, deși sensul rural general este contrazis.

**Fără promovare sau scoruri noi. Următorul pas:** ablație offline cu TDD pe
predicțiile salvate: sens D1/Luna × grafie D1/verificare deterministă a ocurenței
exacte, POS neschimbat. Separăm câștigurile/pierderile eligibile de acceptările
respinse/neclare150/50; calitatea martorului rămâne distinctă de sens. Diagnostic
pentru compuse/definiții circulare și contradicții copil–părinte; eventualele
abțineri sunt experimente, nu corecții ale scorurilor. Fără LLM, evaluări noi sau DB.

Leftovers: lipsa goldului independent per sens; subset nativ23/11 forme;95 ocurențe
fără definiții;34 forme inițiale fără contexte; grafie/POS care blochează dovezi
valide; interpretări figurate; calitate/limbă; inconsistențe lexicale. Consensul
între modele nu rezolvă automat aceste limite. Nu folosim Luna drept profesor D1
fără verificări suplimentare și nu extindem încă rularea la inventarul complet.

## 2026-11-14 · Simularea grafiei pe loturile 150/50

Am încrucișat grafia D1 și verificarea formei exacte cu sensurile deja salvate
din D1 (ordinea normală a criteriilor) și Luna. Toate cele patru variante folosesc
același POS spaCy și aceeași regulă de agregare. Cele două variante cu grafia D1
reproduc predicțiile înghețate pe toate cele 146 de contexte. Experimentul a folosit
exclusiv fișiere locale, cu rețeaua și conexiunile la DB blocate.

Verificarea exactă compară forma cu textul la fiecare interval salvat și verifică
marginile cuvântului. Păstrează majusculele, diacriticele și punctele de cod Unicode.
Toate cele 153 de ocurențe au trecut. Selecția inițială cerea deja prezența formei
exacte. Rezultatul măsoară efectul înlocuirii filtrului de grafie pe această selecție.
Cazurile în care o grafie atestată desemnează alt cuvânt depind în continuare de sens.

În tabel, săgeata arată trecerea de la grafia D1 la verificarea exactă. Referința
este auditul contextual existent. Unitatea este contextul. Pe 150 există 32 de
contexte cu sensuri evaluate (23 eligibile, 6 respinse, 3 neclare), iar pe 50 sunt
21 (12 eligibile, 6 respinse, 3 neclare). Ele acoperă 23 și respectiv 11 forme.

| Lot | Sens | Eligibile acceptate | Respinse acceptate | Neclare acceptate |
|---|---|---:|---:|---:|
| 150 | D1 | 7 → 9 | 0 → 0 | 1 → 1 |
| 150 | Luna | 14 → 17 | 1 → 1 | 0 → 0 |
| 50 | D1 | 4 → 5 | 1 → 1 | 0 → 0 |
| 50 | Luna | 4 → 8 | 0 → 1 | 0 → 1 |

Nicio acceptare anterioară pierdută. Pe 150, ambele modele recuperează câte un
context pentru *repartizat* și *zonal*. Luna recuperează și *chimir*. D1 păstrează
acceptarea neclară *zirconiu* (piatră de bijuterie versus definiția metalului).
Luna păstrează *sexual*, respins în audit pentru calitatea traducerii.

Pe 50, D1 recuperează *urni* și păstrează eroarea *otel* în pasajul despre fontă
și oțel. Luna recuperează *tunet*, *lemn ceruit* și două contexte *polei*. Adaugă
o acceptare respinsă (*rănire*, listă medicală incoerentă) și una neclară (alt
*ceruit*, titlu eliptic de produs). Ambele utilizări *otel* cu sensul de oțel sunt
respinse de Luna. În total rămân blocate de POS două contexte eligibile pe fiecare
lot dintre cele acceptate semantic de Luna.

Lotul complet include și 35/58 contexte fără definiții. Niciunul nu este acceptat
în vreo variantă. În aceste contexte deciziile finale neclare cresc de la 6 la 22
pe 150 și de la 9 la 41 pe 50, deoarece dispare o parte dintre respingerile pe
grafie. Toate cele 209 perechi sunt reprezentate în cele 146 de rânduri de rezultat.

**Decizie.** Păstrăm forma exactă drept verificare mecanică a grafiei în experimente.
Pentru promovarea automată a contextelor, costul observat pe 50 justifică un test
suplimentar. Indicatorii locali de suprafață sunt deja goi pentru *sexual*, *rănire*
și titlul *ceruit*, deci simpla lor activare ar păstra aceste acceptări.
Următorul pas recomandat este să simulăm cerința unei a doua atestări în alt
document pentru aceeași formă și același sens, folosind perechile și identificatorii
documentelor deja salvați. Numărăm câte acceptări respinse sau neclare elimină
și câte contexte eligibile devin neclare din lipsa unui al doilea document.
Raportăm separat formele cu un singur document disponibil, mai ales pe lotul 150
unde selecția a fost limitată. Rămâne deschis diagnosticul contradicțiilor între
definiții, inclusiv *țărancă*.

[Decizii pe context](../research/2026-11-14-spelling-ablation/comparison.csv) ·
[Matrice, tranziții, numitori și hashuri](../research/2026-11-14-spelling-ablation/report.json)

Reproducere din checkout, în mediul Python al proiectului, cu o destinație nouă:

```sh
PYTHONPATH=../pr85-86-review-2026-11-04/offline-guard:src python -m classificator.evaluation.spelling_ablation \
  docs/research/2026-11-10-luna-sense-pairs \
  ../usage-evidence-2026-11-08/package/contexts.csv \
  docs/research/2026-11-09-spacy-pos/comparison.csv \
  /tmp/spelling-ablation-replay
```

13 teste noi. Suita offline a trecut cu 1.342 teste, 78 omise și 479 subteste.
O a doua rulare a reprodus identic CSV-ul și raportul JSON. Recalculul independent
a confirmat toate cele 584 de predicții pe context.

## 2026-11-14 · Confirmarea într-un al doilea document

Am simulat cerința de confirmare pe cele 209 perechi înghețate. Punctul de plecare
este grafia exactă, POS spaCy și sensul salvat al modelului respectiv (D1 în
ordinea normală a criteriilor, respectiv Luna). Pentru fiecare ocurență dintr-un
context acceptat, cel puțin un sens susținut trebuie să aibă același identificator
de sens lexical (`sense_sha256`) într-un alt document acceptat la pasul inițial.
Potrivirea cere aceeași formă exactă, același ID din inventar, același lot și
același model. Documentele se disting prin hashul textului normalizat FineWeb.
Relația se calculează o singură dată pe predicțiile de bază. Două documente se
pot confirma reciproc. Repetarea în același document nu adaugă dovezi.
O confirmare lipsă mută acceptarea la „neclar”. Auditul existent intervine doar
la numărarea rezultatelor.

| Lot | Sens | Eligibile acceptate înainte → după | Eligibile pierdute | Acceptări respinse eliminate / inițiale | Acceptări neclare eliminate / inițiale |
|---|---|---:|---:|---:|---:|
| 150 | D1 | 9 → 4 | 5 | 0 / 0 | 1 / 1 |
| 150 | Luna | 17 → 8 | 9 | 1 / 1 | 0 / 0 |
| 50 | D1 | 5 → 4 | 1 | 1 / 1 | 0 / 0 |
| 50 | Luna | 8 → 7 | 1 | 1 / 1 | 0 / 1 |

Cifrele sunt contexte. Pe 150 sunt 23 eligibile, 6 respinse și 3 neclare în cele
32 de contexte cu sensuri evaluate. Pe 50 sunt 12, 6 și 3 în cele 21 de contexte
cu sensuri evaluate. Celelalte 93 de contexte au rămas în fișierul comparativ și
nu aveau acceptări de confirmat. Au fost verificate 153 de ocurențe în total.

Pe 150, Luna elimină *sexual* și pierde nouă contexte eligibile. Cinci dintre ele
(*caz, repartizat, chimir, versant, pinot*) au doar un document în selecția
înghețată, deși sursa locală oferă două. Celelalte patru (*idiot, gentleman,
amnistie, diorit*) au câte două documente în selecție, dar regula nu găsește
o potrivire acceptată. D1 elimină acceptarea neclară *zirconiu* și pierde cinci
contexte eligibile, dintre care patru cu un singur document selectat.

Pe 50, D1 elimină acceptarea *otel* cu sensul de hotel în contextul despre oțel.
Luna elimină lista medicală *rănire*. Ambele pierd *ierarhiza*, pentru care
sursa locală are un singur document. Titlul eliptic cu *ceruit* rămâne acceptat
de Luna, deoarece două sensuri candidate coincid cu cele susținute în pasajul
eligibil despre lemnul ceruit. Astfel, o atestare bună poate confirma o interpretare
posibilă chiar dacă utilizarea din fragmentul țintă rămâne ambiguă.

**Acoperire.** Dintre formele cu perechi evaluate, 14/23 pe 150 și 1/11 pe 50 au
un singur document în selecție. Incluzând formele fără definiții, proporțiile sunt
15/41 și 3/41. Dacă numărăm toate documentele disponibile în pachetul local
pentru aceste forme, 2/41 și respectiv 3/41 au un singur document. Pentru
documentele din afara grilei nu există aici o predicție comparabilă pe aceleași
perechi. Două hashuri diferite atestă conținuturi distincte, care pot proveni
totuși din surse înrudite.

**Decizie.** Păstrăm a doua atestare ca indiciu suplimentar în exportul de dovezi.
Costul pe lotul 150 exclude folosirea ei ca filtru obligatoriu pentru toate formele.
Următorul pas recomandat este atașarea identificatorilor de document și sens la
contextele confirmate și raportarea distinctă a formelor cu un singur document.
Calitatea sau claritatea fragmentului țintă necesită dovezi din fragmentul însuși.
Scorurile de raritate rămân cele existente.

[Comparație pe context](../research/2026-11-14-document-confirmation/comparison.csv) ·
[Ocurențe, sensuri și documente care se confirmă](../research/2026-11-14-document-confirmation/witnesses.csv) ·
[Rezultate și proveniență](../research/2026-11-14-document-confirmation/report.json)

Reproducere offline din checkout, cu o destinație nouă:

```sh
PYTHONPATH=../pr85-86-review-2026-11-04/offline-guard:src python -m classificator.evaluation.document_confirmation \
  docs/research/2026-11-10-luna-sense-pairs \
  ../usage-evidence-2026-11-08/package/contexts.csv \
  docs/research/2026-11-09-spacy-pos/comparison.csv \
  /tmp/document-confirmation-replay
```

Două rulări au produs CSV-uri și raport JSON identice. Recalculul independent
a verificat toate cele 292 de decizii (146 contexte × 2 modele).

## 2026-11-14 · Proveniența confirmării în exportul offline

Opțiunea `--document-confirmation` adaugă dovezile înghețate la exportul CSV.
În `evidence.csv`, `source_documents` numără documentele distincte din fragmentele
FineWeb păstrate local pentru formă. `selected_documents` numără documentele
din selecția experimentului. Fiecare numărătoare are un indicator
`*_single_document` adevărat la exact un document. Zero înseamnă că nu avem
niciun document în acel set. Aceste valori descriu eșantionul păstrat.

| Lot | Contexte păstrate / selectate | Forme cu un document păstrat | Forme cu un document selectat | Contexte confirmate D1 / Luna | Legături D1 / Luna |
|---|---:|---:|---:|---:|---:|
| 150 | 242 / 67 | 8 | 15 | 4 / 8 | 4 / 8 |
| 50 | 79 / 79 | 3 | 3 | 4 / 8 | 6 / 22 |

În `contexts.csv`, `document_sha256` identifică documentul țintă. Fiecare
intrare din `document_witnesses_json` leagă modelul, ocurența exactă și
`sense_sha256` de documentul, contextul și ocurența care confirmă sensul.
Legăturile au direcție. Un context poate avea mai multe ocurențe sau sensuri
susținute. Coloanele `d1_confirmation` și `luna_confirmation` disting confirmarea
pentru toate ocurențele, confirmarea parțială, lipsa confirmării, respingerea în
controlul inițial și lipsa evaluării modelului.

Verificări pe 200 de forme și 321 de contexte. Cele 40 de legături corespund
martorilor salvați. Cele două exporturi sunt identice octet cu octet. Toate
câmpurile anterioare și intrările A/B/C ale modelului coincid cu exportul de
referință. [Verificări și amprente](../research/2026-11-14-optional-document-evidence/verification.json).

Reproducere din checkout, cu o destinație nouă

```sh
PYTHONPATH=../pr85-86-review-2026-11-04/offline-guard:src python scripts/run_usage_evidence.py \
  ../usage-evidence-2026-11-08/inputs-reviewed \
  ../offline-wordfreq-2026-10-24/inventory-frequencies.csv \
  ../fineweb-2026-10-26/source ../corola-2026-10-28/source \
  /tmp/usage-evidence-with-confirmation \
  --document-confirmation docs/research/2026-11-10-luna-sense-pairs \
  docs/research/2026-11-09-spacy-pos/comparison.csv
```

Următorul pas recomandat este verificarea offline a contextelor cu martor
față de auditul fragmentului țintă. Pornim de la titlul ambiguu cu *ceruit*.
Măsurăm câte confirmări susțin un fragment eligibil și câte susțin unul respins
sau neclar, separat pe lot și model. Păstrăm atestarea ca proveniență opțională
pentru inspecție, cu eligibilitatea și scorurile existente.

## 2026-12-13 · Reluarea experimentelor și verificarea offline

Pentru o campanie Luna completă, verificarea strictă include executabilul istoric,
implementarea și fișierele protejate. Ambele comenzi citesc campania și compară
CSV-ul salvat cu proiecția reconstruită într-un director temporar.

```sh
PYTHONPATH=src python scripts/run_codex_sense_pairs.py RUN --offline
PYTHONPATH=src python scripts/run_codex_sense_pairs.py RUN --receipts-only
```

A doua comandă verifică grila, sursele legate de manifest, amprenta protocolului,
cererile, sesiunile, timpii și predicțiile. Pentru campania din 10 noiembrie
au coincis toate cele 209 perechi. Cele 211 fișiere din directorul campaign
și-au păstrat conținutul și timpii de modificare. Verificarea strictă este
blocată de absența executabilului Codex 0.167.0. Verificarea răspunsurilor
singură nu atestă executabilul sau mediul istoric.

Pentru pachetele noi, mută împreună sursele, pachetul și campania, păstrând
structura relativă. La verificarea răspunsurilor se pot indica explicit
`--package` și `--frozen` pentru locațiile din noul arbore. Manifestele vechi
cu căi absolute rămân legate de locațiile înregistrate. Protocoalele de execuție
păstrează legăturile cu mediul original.

La reluare, fiecare campanie semantică acceptă doar o secvență inițială continuă
de răspunsuri valide. Un rezultat incert, o întrerupere în interiorul secvenței
sau lipsa unui răspuns după publicarea CSV-ului impune verificarea arhivei
înainte de recuperare. Un singur proces poate scrie într-o campanie.

## 2026-12-13 · Consolidarea experimentelor semantice

D1 și Luna folosesc aceleași reguli pentru manifest, ordinea fișierelor de
răspuns și publicarea CSV-ului în `semantic_campaign.py`. Verificarea înainte
de încărcare citește același istoric ca reluarea. Publicarea scrie temporar pe
același volum și înlocuiește rezultatul numai după finalizarea scrierii.

Cele trei experimente D1 Choice folosesc `d1_choice.py` pentru apeluri
secvențiale, verificarea modelului și a ordinii opțiunilor, decodare și
reluare. Fiecare experiment definește întrebările, selecția și coloanele
proprii. Experimentul de sens decide local când lipsesc sensurile candidate.
Luna validează separat identitatea și cronologia sesiunilor.

Verificarea pe copii locale a reprodus octet cu octet șapte CSV-uri D1
(321 contexte × 5 variante, 335 ocurențe și 418 perechi în cele două ordini).
Verificarea Luna a reprodus 209 predicții din răspunsurile salvate. Toate
cele 211 fișiere ale campaniei au păstrat conținutul și timpii de modificare.
Aceste verificări măsoară compatibilitatea cu rezultatele istorice.
