# D1: alegerea sensului pentru ocurența exactă

2026-11-09. **Implementat și rulat; fără promovare.** Alegerea explicită a sensului
recuperează contexte utile pe150, dar adaugă acceptări respinse în audit și pierde
un context eligibil pe50. Scorurile de raritate și DB rămân neschimbate.

[Protocol și plan](../plans/2026-11-09-d1-occurrence-sense.md),
[CSV comparație](2026-11-09-d1-occurrence-sense/comparison.csv),
[alegeri/probabilități](2026-11-09-d1-occurrence-sense/predictions.csv),
[raport complet](2026-11-09-d1-occurrence-sense/report.json),
[verificare resurse](2026-11-09-d1-occurrence-sense/verification.json).

## Contract și acoperire

D1 Omni2B F16, native Choice. Aceleași contexte/definiții/POS salvate; nicio
adnotare nouă. Fiecare cerere identifică exact ocurența prin offset și before/
text/after. Toate sensurile locale sunt disponibile, fără veto spaCy, cu definiții
părinte, POS, restricții și relația formei. Auditul, scorurile umane, cohorta și
verdictele locale de limbă/calitate nu ajung în prompt.

ID-uri S1..SN, `none_supported` sau `unclear`; egalitatea probabilităților devine
neclar. `none_supported` înseamnă sens diferit de candidații oferiți, nu inexistență
în română. Sursele sunt incomplete. Lipsa tuturor definițiilor produce abstinență
deterministă, fără apel; răspunsurile native și cele automate rămân distincte.

| Acoperire |150|50|Total|
|---|---:|---:|---:|
|Forme cu contexte existente|125|41|166|
|Contexte|242|79|321|
|Ocurențe exacte|254|81|335|
|Apeluri D1 cu sensuri locale|218|22|240|
|Ocurențe fără definiții, neclar automat|36|59|95|
|Contexte cu cel puțin un apel|207|21|228|
|Forme cu cel puțin un apel|107|11|118|

Cele34 forme fără contexte nu primesc martori inventați. Dintre95 ocurențe fără
sensuri,93 aveau deja `binding_status=no_local_senses`; alte2 elefant erau marcate
unaligned. Sunt95 ocurențe în93 contexte. Mai ales pe50, absența definițiilor
limitează experimentul; numai21/79 contexte au inferență, nu79 răspunsuri D1.

Rezultate native240:131 alegeri de sens,46 `none_supported`,63 `unclear`.
Cu cele95 automate:158 ocurențe neclare. Maximum50 sensuri per cerere.

## Comparație150/50

Control = POS spaCy + grafie/sens D1 salvate. „Sens nou” evaluează numai noua
alegere; hibridul înlocuiește doar sensul din control. Pentru contexte cu mai
multe ocurențe: oricare `none_supported`→incompatible; toate selectate→compatible;
altfel unclear. Politică conservatoare fixată înainte de rulare, nu gold per
ocurență. Celelalte axe pot păstra respingerea chiar dacă sensul devine neclar.

Referință: auditul contextual existent al asistentului, selectat și dependent de
dovezile disponibile. **Nu există gold independent pentru ID-uri de sens.**
Metricile de mai jos sunt eligibilitate contextuală, nu acuratețe de dezambiguizare
sau îmbunătățire a scorurilor de raritate. Lotul50 a fost inspectat repetat;
îl raportăm separat, nu îl prezentăm ca test neatins.

|Lot / variantă|Eligibile acceptate|Respinse în audit acceptate|Nerezolvate acceptate|Abstinențe|Acord total|
|---|---:|---:|---:|---:|---:|
|150 control|66/141|3/67|4/34|58|55,0%|
|150 sens nou singur|92/141|13/67|5/34|89|54,1%|
|150 hibrid|76/141|5/67|4/34|26|59,9%|
|50 control|5/12|3/30|0/37|9|46,8%|
|50 sens nou singur|7/12|5/30|2/37|65|53,2%|
|50 hibrid|4/12|3/30|0/37|10|45,6%|

Tranziții pereche control→hibrid:

|Schimbare|150|50|Total|
|---|---:|---:|---:|
|Acceptări eligibile câștigate|21|0|21|
|Acceptări eligibile pierdute|11|1|12|
|Acceptări respinse în audit adăugate|3|0|3|
|Acceptări respinse în audit eliminate|1|0|1|

Global: eligibile acceptate71→80, respinse acceptate6→8. Precizia acceptărilor
față de audit87,7%→87,0%; recall46,4%→52,3%. Acceptăm mai multe contexte bune,
dar și mai multe greșite; acordul total53,0%→56,4% nu justifică promovarea.

Matrici hibrid; rând audit, coloane acceptat/respins/neclar:

|Lot / audit|Acceptat|Respins|Neclar|
|---|---:|---:|---:|
|150 eligibil|76|52|13|
|150 respins|5|59|3|
|150 nerezolvat|4|20|10|
|50 eligibil|4|7|1|
|50 respins|3|25|2|
|50 nerezolvat|0|30|7|

În cele93 contexte fără inferență, hibridul rămâne identic cu controlul.
Referințele acestora:40 respinse,53 nerezolvate, zero eligibile. Acordul aparent
al sensului singur pe50 beneficiază de abstinențele automate; nu dovedește că
D1 a rezolvat acele contexte. Raportul JSON separă cu/fără inferență și numărul
de candidați. Pe subsetul apelat:153 eligibile,57 respinse,18 nerezolvate.

## Ce ajută și unde greșește

Exemplele interpretează rezultatele față de auditul existent; nu adaugă etichete
și nu modifică scoruri sau referințe.

- Recuperează21 contexte eligibile pe150: plastic, adăugat×2, sărăcie, crescut,
  marfă×2, public×2, uimitor, ai, descoperi, inerție, masca, sintetic, acoperire,
  numitor, cât, caz, martor, masa. Câștigurile sunt contextuale: alte fragmente
  pentru crescut/descoperi se pierd.
- Elimină acceptarea fragmentului francez pentru **flanc**, acum none_supported.
  Nu demonstrează un detector general de limbă.
- **otel×2** rămâne greșit: selectează singura definiție „hotel” în contexte despre
  oțel inoxidabil/fontă. ID valid și probabilitate maximă nu confirmă relația
  semantică; instrucțiunea despre diacritice nu este suficientă.
- Trei acceptări greșite noi: **dorian** în numele Dorian Micu→sensul referitor la
  dorieni; **roman** în Roman Iagupov→o expresie despre limba romană; **acoperire**
  într-un fragment VPN incoerent→definiția generală. Numele proprii și calitatea
  semantică rămân probleme distincte de POS. Hibridul păstrează compararea POS
  globală din control, nu verifică POS-ul sensului selectat: la dorian, spaCy
  observă NOUN, dar sensul ales este ADJ. Acest mismatch merită raportat separat;
  nu justifică un veto automat, fiind posibile conversiuni și erori ale taggerului.
- Pierde11 eligibile pe150: disputat, tanc, înșelat, xilem, semn, glandular×2,
  entropie, la, crescut, descoperi. Pe50 pierde **țărancă** din citatul literar
  „țărancă după înfățișare”, devenit neclar, deși sensul rural este disponibil.
- **tanc** militar T-14→none_supported, deși S6 descrie mașina blindată de luptă.
  **disputat** în „a disputat trei jocuri”→none_supported, deși sensul verbal
  există între candidați. Aici lipsa dovezilor nu explică singură eșecul.

Semnal exploratoriu, nu cauză demonstrată:24/25 contexte eligibile respinse de
sensul singur au peste5 candidați. Tot în această categorie se concentrează și
câștigurile. Complexitatea listei și concurența dintre definiții sunt ipoteze de
testat; nu introducem praguri sau excepții per cuvânt după rezultate. Cu un singur
candidat, D1 acceptă toate4 contexte respinse din acel subset: simplificarea listei
nu garantează siguranța.

## Recomandare

Păstrăm baseline-ul și datele pilotului; **nu aplicăm noul hibrid** și nu schimbăm
raritatea. Pas imediat fără alte apeluri: diagnostic al distribuțiilor salvate
pe număr de candidați, probabilitate/marjă și contradicții între POS-ul sensului
selectat și cel observat, cu costurile abstinenței raportate150/50. Fără praguri
alese pe50 sau promovare retrospectivă.

Următorul experiment recomandat: verificare contrastivă **ocurență +
un singur sens**, cu susținut/contrazis/neclar, apoi agregare deterministă.
Astfel separăm verificarea unei definiții de competiția între multe ID-uri.
Toate sensurile locale rămân eligibile pentru verificare, fără veto spaCy.

Înainte de apeluri: protocol fix, aceleași contexte/surse; controale de ordine
pentru listă și controale negative de sens construite mecanic, raportate separat
ca verificări de consistență, nu gold natural nou. Comparație cu acest Choice,
aceleași metrici pereche150/50. Nicio regulă de excepție pentru cuvintele de mai
sus. Costul unei rulări exhaustive per sens ar fi2019 perechi; un pilot limitat
poate fi ales prin regulă înghețată după numărul de sensuri și cohortă, fără
filtrare după eticheta auditului.

Limbă, grafie/nume proprii și coerența textului necesită rezultate distincte;
un sens selectat nu le certifică. Completarea definițiilor din sursele locale
pentru cele95 ocurențe fără sensuri este un fir separat, util mai ales pe50;
nu confundăm acoperirea mai bună cu dezambiguizarea mai bună. Niciun experiment
suplimentar sau apel nu a fost rulat în această etapă.

## Verificare și regenerare

- 23 teste suplimentare, inclusiv regrese pentru offset negativ, candidat lipsă,
  definiție-părinte, ID străin, reluare, mai multe ocurențe, resurse și runtime.
  Suită offline:1283 passed,78 skipped,479 subtests; Ruff PASS.
- 240 cereri complete, fără suprapuneri; aproximativ132 secunde între primul și
  ultimul transfer. Qwen descărcat3 ori, inclusiv reaparițiile externe.
- RAM disponibil estimat21,28GiB înainte de încărcare; minimum13,29GiB la apeluri.
  Maximum6712 tokeni reali, sub bugetul13435 și contextul16384. Parallel1.
- 2034 inputuri protejate intacte; native receipts, protocol, cod, model și
  runtime verificate; D1 propriu descărcat. Replay offline identic.
- Nicio conexiune DB; runnerul blochează psycopg.connect. Fără evaluări noi.

Din checkout, cu `PY` setat la mediul Python existent și `BASE` la directorul local
`/Users/fabian/git/word-rarity-classifier/build/d1`:

```sh
export PYTHONPATH=src
"$PY" scripts/prepare_d1_sense.py "$BASE/observed-pos-2026-11-08" \
  "$BASE/occurrence-evidence-2026-11-09/package" "$BASE/occurrence-sense-NEW"
# Numai pentru o nouă rulare autorizată; încarcă D1 și face apeluri secvențiale:
"$PY" scripts/run_d1_score_experiment.py "$BASE/occurrence-sense-NEW"
# Offline; output nou, fără suprascriere:
"$PY" scripts/compare_d1_sense.py "$BASE/occurrence-sense-2026-11-09" \
  "$BASE/occurrence-sense-2026-11-09/replay-NEW"
```

Replay verifică implementarea înghețată; folosiți revizia acestui experiment dacă
codul evoluează. Nu rescrieți hash-uri istorice. Cererile/textele integrale rămân
local; CSV-urile, probabilitățile, protocolul, bugetele și verificarea sunt versionate.
