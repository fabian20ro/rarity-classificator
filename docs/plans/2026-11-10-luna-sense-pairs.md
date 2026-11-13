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
