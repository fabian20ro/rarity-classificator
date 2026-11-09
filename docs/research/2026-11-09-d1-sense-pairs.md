# D1: verificarea individuală a sensului

2026-11-09. **Pilot complet; fără promovare.** Verificarea unei singure definiții
reduce unele acceptări greșite, dar respinge prea multe contexte eligibile din
subsetul150. Una dintre confuziile otel/hotel persistă. Nu recomand încă o serie
de reglaje locale ale promptului pentru a transforma D1 în validator semantic.

[Plan](../plans/2026-11-09-d1-sense-pairs.md),
[selecție](2026-11-09-d1-sense-pairs/selection.csv),
[comparație](2026-11-09-d1-sense-pairs/comparison.csv),
[distribuții native](2026-11-09-d1-sense-pairs/predictions.csv),
[ordine](2026-11-09-d1-sense-pairs/order-comparison.csv),
[raport complet](2026-11-09-d1-sense-pairs/report.json),
[verificare](2026-11-09-d1-sense-pairs/verification.json).

## Protocol și acoperire

D1 Omni2B F16; aceleași dovezi locale, fără audit/scoruri/cohortă/alegeri anterioare
în prompt. O cerere = ocurența exactă + o definiție, inclusiv părinți, POS,
restricții și relația formei. Nu presupunem că definiția oferită este potrivită;
nu corectăm diacriticele. Trei răspunsuri native: supported/contradicted/unclear.
Egalitate→unclear. Nu există evaluări umane noi sau modificări de scor/DB.

Selecție deterministă, înghețată înainte de rulare: cohortă×număr maxim de sensuri
1/2–5/>5, ordine SHA256 cu seed fix, maximum60 perechi/celulă. Un context intră
cu toate ocurențele și toate sensurile; dacă nu încape în buget, este exclus
integral. Fără selecție după greșeli sau referințe. Subsetul favorizează costuri
care încap în plafon; nu este eșantion reprezentativ pentru întregul inventar.

|Acoperire|150|50|Total|
|---|---:|---:|---:|
|Contexte cu inferență|32|21|53|
|Forme cu inferență|23|11|34|
|Contexte fără definiții, automate|35|58|93|
|Contexte comparate|67|79|146|
|Forme în comparație|41|41|82|
|Perechi ocurență–sens|133|76|209|
|Apeluri, ambele ordini|266|152|418|

58 ocurențe au perechi;95 fără definiții rămân neclare automat:153 ocurențe în
comparație. Pe150 este un subset din242 contexte; pe50 sunt toate79 contextele
existente. Cei93 martori fără sensuri nu reprezintă inferențe noi. Raportul JSON
separă toate contextele de cele32/21 cu apeluri.

Fiecare pereche primește ambele ordini ale criteriilor, cu identități distincte
și verificarea ordinii cheilor în payload/receipt. Perechile sunt adiacente;
AB/BA contrabalansat prin hash:105/104. Controlul modifică payloadul trimis, fără
a presupune cum îl serializează intern backendul. Nu adăugăm negative sintetice:
definiția unui alt cuvânt nu este automat un exemplu incompatibil sigur.

Agregare fixă, fără praguri ajustate:

- Ocurență: oricare sens supported→compatible; toate contradicted→incompatible
  față de candidații furnizați; restul unclear. Fără definiții→unclear.
- Context: oricare ocurență incompatible; altfel toate compatible; altfel unclear.
- Hibrid: grafie D1 și POS spaCy salvate + noul sens; nu schimbăm celelalte axe.
- Consens diagnostic: orice dezacord al perechii între ordini devine unclear,
  apoi aceeași agregare. Nu alegem ordinea mai favorabilă după rezultate.

## Comparație pe aceleași contexte

Referință: audit contextual existent al asistentului. Nu există gold independent
per definiție, iar50 nu este holdout neatins. Tabelul de acceptări de mai jos este
identic pe subsetul cu inferență și pe cel complet: contextele fără definiții
nu produc acceptări în niciuna dintre variante.

|Lot / variantă|Eligibile acceptate|Respinse în audit acceptate|Nerezolvate acceptate|
|---|---:|---:|---:|
|150 baseline spaCy + D1 istoric|16/23|1/6|2/3|
|150 Choice, lista de sensuri|17/23|1/6|2/3|
|150 perechi, ordine normală|7/23|0/6|1/3|
|150 perechi, ordine inversată|8/23|0/6|1/3|
|150 consens per pereche|7/23|0/6|1/3|
|50 baseline spaCy + D1 istoric|5/12|3/6|0/3|
|50 Choice, lista de sensuri|4/12|3/6|0/3|
|50 perechi, ordine normală|4/12|1/6|0/3|
|50 perechi, ordine inversată|4/12|1/6|0/3|
|50 consens per pereche|4/12|1/6|0/3|

Numitorii sunt referințele din contextele cu inferență. Pentru toate146 contexte,
suporturile sunt150:23 eligibile/22 respinse/22 nerezolvate și50:12/30/37.
Numărul acceptărilor rămâne același; matricile complete sunt în JSON/CSV.

Față de Choice, pe150 ordinea normală pierde10 acceptări eligibile, fără recuperări,
pentru eliminarea unei acceptări respinse. Ordinea inversată pierde9. Pe50 există
un câștig și o pierdere eligibilă, care se compensează, plus2 respinse eliminate.
Consensul coincide aici cu ordinea normală; acordul nu adaugă adevăr independent.

Sensul singur, fără grafia/POS-ul hibridului, acceptă9 eligibile și0 respinse pe150
în ordinea normală (10/0 inversată), respectiv5 eligibile și1 respinsă pe50 în
ambele ordini. Celelalte axe maschează unele schimbări semantice; raportăm hibridul
și ocurențele distinct. Acestea nu sunt erori de raritate în niveluri1–5.

## Sensibilitate între ordini

**21/209 perechi (10,0%)** își schimbă verdictul:17/133 pe150,4/76 pe50.

|Verdict normal→inversat|Perechi|
|---|---:|
|contradicted→contradicted|163|
|supported→supported|24|
|unclear→unclear|1|
|unclear→contradicted|18|
|contradicted→supported|2|
|unclear→supported|1|

Numărul unclear scade20→1; supported24→27. Diferența maximă dintre probabilitățile
aceleiași etichete este0,1094. La nivel de sens contextual diferă7 contexte;
la nivel hibrid numai3: gentleman unclear→compatible, caftan și zirconiu unclear→
incompatible. Niciun verdict hibrid din50 nu diferă între ordini.

AB/BA reduce confuzia cu timpul rulării, dar nu avem repetări ale exact aceleiași
ordini pentru a separa complet efectul ordinii de instabilitatea execuției. Nu
interpretăm rata mare de contradicted ca dovadă izolată de bias: majoritatea
alternativelor pot fi firesc nepotrivite, iar per-pereche nu avem etichete gold.
Totuși diferențele observate exclud presupunerea unei decizii semantice robuste.

## Ce s-a reparat și ce s-a pierdut

- **otel inoxidabil**: definiția hotelului este acum contrazisă. Dar în contextul
  **fontă și otel**, aceeași definiție este în continuare supported. O contradicție
  semantică evidentă în audit rămâne acceptată; schimbarea nu rezolvă regula grafiei.
- **țărancă după înfățișare**: recuperată pe50, însă prin definiția circulară
  „Femeie-țărancă”. Definițiile explicite despre locuirea rurală sunt neclare în
  ordinea normală. Acceptarea contextuală nu demonstrează alegerea fină a sensului.
- **tunet**: pierdut pe50; toate cele4 sensuri sunt contrazise, inclusiv unul care
  descrie zgomotul puternic/răsunător. Nu este doar o lipsă de definiții.
- Pe150 se pierd **euro×2, funcționare×2, amnistie×2, diorit, caz, idiot**, plus
  **gentleman** în ordinea normală. POS greșit poate contribui la idiot, dar nu
  explică euro/funcționare. Nu introducem excepții pentru aceste cuvinte.
- **sexual** pe150 și **rănire** pe50 devin respinse, în acord cu auditul contextual
  de calitate. Aceste câștiguri nu reprezintă etichete independente de sens corect.

Prin urmare există îmbunătățiri locale, dar costul în contexte valide este prea
mare pentru promovarea ca filtru semantic. Nu ajustăm praguri pe același set ca
să ascundem regresia și nu rescriem referințele sau scorurile umane.

## Recomandarea următoare

**Oprim reglajele succesive de prompt D1 pentru acest rol; păstrăm fluxul
conservator existent.** D1 poate rămâne semnal experimental, nu validator autonom
pentru sens sau criteriu de promovare a scorurilor.

Dacă mai investim într-un experiment, recomand unul comparativ cu un evaluator
mai puternic, prin transportul GPT/Codex sau Qwen deja disponibil în proiect:
aceleași209 perechi și dovezi înghețate, fără audit/scoruri în prompt, apeluri
secvențiale și aceeași agregare. Prefer transportul GPT pentru a evita încărcarea
unui model local mare; interfața semantică trebuie adaptată și testată, nu reutilizat
promptul de raritate. Nu presupunem dinainte că evaluatorul alternativ este corect.

Scopul este separarea unei limite D1 de o problemă a sarcinii/datelor. Comparația
rămâne pe aceleași53 contexte cu inferență, cu pierderile eligibile și acceptările
respinse raportate împreună. Etichetele evaluatorului nu devin gold și nu modifică
scoruri. Un rezultat mai bun trebuie susținut de cazuri concrete, nu doar acord.
Nu cerem noi evaluări umane și nu lansăm acest experiment suplimentar aici.

Leftovers: semantică românească nesigură, definiții circulare/redundante, POS
imperfect, separarea calității/limbii/nume propriu,95 ocurențe fără definiții,
34 forme inițiale fără contexte, selecție limitată și audit neindependent.

## Verificare și reproducere

- 16 teste noi;1314 passed,78 skipped,479 subtests; Ruff PASS.
- 418 cereri complete secvențiale, fără suprapuneri; aproximativ97,9 secunde.
- RAM disponibil estimat22,38GiB înainte de încărcare/min15,76GiB înainte de apeluri.
  Qwen descărcat2 ori conform autorizării; D1 propriu descărcat la final.
- Maximum830 tokeni reali, sub buget5456 și context16384; parallel1.
- 2383 inputuri protejate intacte. Verificare model/runtime/cod/inputuri, ordinea
  criteriilor și controlul istoric PASS. Replay offline identic; recalcul independent.
- Fără DB; runnerul blochează psycopg.connect. Fără evaluări umane noi. Niciun
  model alternativ sau alt prompt nu a fost rulat după cele418 cereri înghețate.

Din checkout, cu `PY` indicând mediul Python existent și `BASE` directorul
`/Users/fabian/git/word-rarity-classifier/build/d1`:

```sh
export PYTHONPATH=src
"$PY" scripts/prepare_d1_sense_pairs.py "$BASE/occurrence-sense-2026-11-09" \
  "$BASE/sense-pairs-NEW" --baseline-revision 31dd296
# Numai pentru o nouă rulare autorizată, cu încărcare D1:
"$PY" scripts/run_d1_score_experiment.py "$BASE/sense-pairs-NEW"
# Offline, pentru rezultatele existente; output nou obligatoriu:
"$PY" scripts/compare_d1_sense.py "$BASE/sense-pairs-2026-11-09" \
  "$BASE/sense-pairs-2026-11-09/replay-NEW"
```

Codul rundei noi trebuie să corespundă protocolului înghețat; pentru arhive,
verificatorul acceptă explicit `--implementation-revision COMMIT`. Verifică
SHA-urile reale prin Git, inclusiv runnerul istoric; nu rescrie manifestele vechi.
Textele/cererile integrale rămân local. CSV-uri, probabilități, selecție, bugete,
protocol și dovada de resurse sunt versionate.
