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
