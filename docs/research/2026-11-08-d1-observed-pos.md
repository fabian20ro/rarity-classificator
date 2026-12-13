# D1: POS observat + comparație deterministă

2026-11-08. Implementat cu TDD;321/321 apeluri secvențiale pe contextele existente.
Candidatul combinat recuperează unele contexte, dar identificarea POS rămâne slabă
și lotul50 regresează. **Fără integrare sau regulă automată de respingere.**

## Ce s-a schimbat

Modelul primește numai word/context, fără definiții, POS permise, audit, scoruri
sau frecvențe. O singură întrebare Choice,19 categorii explicite inclusiv other și
unclear. Argmax, egalități→unclear. Eșecul tehnic oprește campania; nu devine neclar.
Taxonomia și instrucțiunile au fost înghețate înaintea inferenței.

Codul compară categoria observată cu POS-urile locale normalizate. Rezultatul este
`category_compatibility`, `scope=pos_category_only`, `morphology_status=not_inferred`.
Genul, numărul, tranzitivitatea și restricțiile nu sunt certificate de această
observație. Etichetele originale, restricțiile per sens și relațiile formei sunt
păstrate, cu hash lexical. Nu unim restricțiile mai multor sensuri într-o regulă.
Notele de paradigmă nu devin restricții; etichetele mixte/necunoscute rămân explicite.

Pentru comparația combinată, înlocuim numai vechiul verdict POS. Grafia și sensul
provin din cele963 apeluri existente. Sensul avea deja cerința despre POS/restricțiile
aceleiași utilizări; aceasta nu garantează că modelul o respectă. Agregarea rămâne:
orice incompatibil respinge, toate compatibile acceptă, altfel neclar. Nu fabricăm
probabilități comune. Noul POS verifică un contract mai îngust decât vechea întrebare
POS+restricții; diferența face parte din interpretarea experimentului.

## Recunoașterea POS: diagnostic direct

Auditul are POS observat numai pe153 contexte eligibile;168 contexte respinse sau
nerezolvate nu au referință POS. Din153,129 au categorie canonică neambiguă;
24 etichete generice/mixte sunt excluse numai din acest diagnostic direct.
Toate321 rămân în comparația agregată.

| Subset explicit | Acord categorie |
|---|---:|
| Total |57/129 =44,2%|
| Lot150 |54/120 =45,0%|
| Lot50 |3/9 =33,3%|

Referințele sunt ale asistentului, nu gold uman independent. Acest subset selectat
nu reprezintă inventarul. Auditul de categorie nu validează morfologia fină.

Sanity check post-hoc, fără schimbarea regulii: referințele129 conțin81 substantive,
30 adjective,9 adverbe,5 participii verbale,2 prepoziții,1 adjectiv pronominal și
1 conjuncție. **Constant noun ar avea81/129=62,8%**, peste57/129 pentru D1.
Nu propunem acest clasificator constant pentru utilizare reală.

D1 a ales other104/321 și unclear2/321. Regula înghețată mapează ambele la
compatibilitate POS neclară. Apartenența de categorie rezultată:125 compatibile,
74 incompatibile,122 neclare. Categoriile native dominante: adjective81, noun66,
proper_noun15, participiu verbal14, supine14; toate distribuțiile sunt exportate.

Probabilitățile native sunt difuze: mediana maximului0,184; numai1/321 are maximul
>0,5 (maximul global0,514). Acestea sunt descrieri post-hoc, nu praguri de acceptare
sau probabilități calibrate ale corectitudinii. Nu ajustăm deciziile retrospectiv.

## Candidatul combinat: joint → trei axe → POS observat

| Metrică față de audit | Joint | Trei axe | POS observat |
|---|---:|---:|---:|
| Eligibil acceptat |40|38|47|
| Eligibil respins |2|101|56|
| Respins în audit, acceptat |4|2|1|
| Nerezolvat în audit, acceptat |4|5|5|
| Neclar total |260|27|93|
| Acceptări confirmate |40/48=83,3%|38/45=84,4%|47/53=88,7%|
| Recall eligibile |26,1%|24,8%|30,7%|
| Acord exact |36,8%|42,4%|44,2%|
| Balanced agreement |43,95%|42,96%|45,53%|

Matrice nouă: rând audit, coloană candidat.

| Audit → candidat | Compatibil | Incompatibil | Neclar |
|---|---:|---:|---:|
| Eligibil |47|56|50|
| Respins |1|74|22|
| Nerezolvat |5|45|21|

Față de cele trei axe:25 acceptări eligibile câștigate,16 pierdute. Nicio acceptare
nouă a unei respingeri; una dintre cele două vechi devine neclară. Cele5 acceptări
ale referințelor nerezolvate rămân. Scăderea respingerilor eligibile este utilă,
dar56/153 rămân respinse și recunoașterea POS nu este validată.

## Separat150/50

| Metrică |150: trei axe→nou (242 contexte)|50: trei axe→nou (79 contexte)|
|---|---:|---:|
| Eligibil acceptat |33→47 din141|5→0 din12|
| Eligibil respins |94→46|7→10|
| Respins→acceptat |0→0|2→1|
| Nerezolvat→acceptat |3→3|2→2|
| Neclar |21→79|6→14|
| Eligibile câștigate/pierdute |25/11|0/5|

**Lotul50 pierde toate cele5 acceptări eligibile anterioare.** Creșterea globală
nu este o îmbunătățire consistentă. Lotul50 a fost selectat pentru ambiguități;
nu extrapolăm procentele sale la populație.

## Erori și limite confirmate offline

- `meci`→gerunziu într-un context de fotbal; `cioareci`→adjectiv în ambele contexte;
  `lăcuire`→other/adjectiv. Acestea nu sunt probleme rezolvate de compararea listelor.
- Un `otel` rămâne noun și este acceptat final, deși fragmentul înseamnă oțel iar
  definiția furnizată hotel. Celălalt devine other/neclar, nu respingere semantică
  demonstrată. POS comun nu distinge două sensuri cu aceeași categorie.
- `zirconiu`×2, `căldicel`×2 și `transportat` rămân acceptate cu auditul nerezolvat.
- Cinci observații diferă de POS-ul explicit al auditului, dar găsesc alt POS permis
  al aceleiași forme. Două sunt acceptate final: `nordic` este identificat noun
  într-o utilizare adjectivală; `idiot` adjective într-o utilizare substantivală.
  Celelalte sunt `tare`×2 și `uimitor`.

Prin urmare, **47 contexte eligibile acceptate nu înseamnă47 analize POS corecte**.
Categoria nouă și răspunsul istoric despre sens pot susține lecturi diferite.
Instrucțiunea despre aceeași utilizare nu constituie o legătură verificabilă între
cele două răspunsuri. Etichetele auditului rămân intacte; nu le ajustăm pentru acord.

`category_vs_aggregate_audit_diagnostic` din JSON compară apartenența POS cu
verdictul complet de audit, nu cu gold POS. Pentru acordul POS propriu-zis folosiți
numai `pos_reference`, cu limitele de selecție descrise mai sus.

## Recomandarea următoare

1. Păstrăm scorurile, baseline-ul numeric și blocarea promovării automate. D1 nu
   devine arbitru POS sau regulă de respingere a mărturiilor corpusului.
2. Următorul baseline propus: **tagger POS românesc specializat**, pe aceleași
   fragmente și aceleași referințe existente. Scop: separarea dificultății datelor
   de limitările D1 în recunoașterea gramaticală, fără o nouă evaluare umană.
3. Candidat verificat documentar: spaCy `ro_core_news_sm`, pipeline românesc pentru
   CPU cu tagger și parser. Cardul oficial disponibil descrie versiunea3.7.0,
   compatibilitate spaCy>=3.7,<3.8 și licența modeluluiCC BY-SA4.0. Într-un experiment
   viitor fixăm versiunea/hash-ul și folosim mediu izolat compatibil; nu modificăm
   mediul proiectului implicit. [Model card oficial](https://huggingface.co/spacy/ro_core_news_sm),
   [documentație română spaCy](https://spacy.io/models/ro).
4. Păstrăm forma/diacriticele și offseturile tokenilor; multiple apariții/POS
   divergente rămân neclare. Mapăm explicit taxonomia și trăsăturile morfologice,
   păstrând originalul. Raportăm acoperirea exactă, acordul POS pe129 referințe și
   efectul agregat150/50; fără a presupune că modelul de știri funcționează la fel
   pe fragmente web, arhaisme și forme rare.
5. O potrivire POS trebuie legată de sensul aceleiași apariții înainte de orice
   integrare. Acest lucru rămâne deschis chiar dacă taggerul dedicat va fi mai bun.

Nu am instalat, descărcat sau rulat spaCy în această iterație. Nu am rulat alte
experimente D1 după cele321 apeluri. Performanța taggerului este de verificat.

## Implementare și verificare

- Collectorul existent acceptă vocabularul de răspuns al întrebării înghețate;
  variantele cu3 clase rămân compatibile. Proiecția observată este doar word/context.
- Matcher CSV separat, normalizare conservatoare și proveniență; comparație
  exclusiv offline cu grafia/sensul din campaniile istorice revalidate.
-20 teste suplimentare:1181passed,78skipped,479subtests; RuffPASS. Red→green pentru
  observație/raport, etichete mixte, continuitatea genului, pregătire; teste ties,
  schema invalidă, reluare și regresii ale variantelor anterioare.
-321 cereri reușite,81,3sec prima→ultima, fără suprapuneri sau retries. RAM proxy
  înainte21,51GiB, minim11,86GiB; Qwen Splash descărcat2ori conform acordului.
  Instanța D1 proprie descărcată la sfârșit.
- Max798tokeni; bound conservator11859/context16384. Bound-ul reutilizează costul
  lexical istoric plus întrebarea nouă, deși noul input exclude lexical.
-1398 inputuri protejate neschimbate; fără DB. Model/weights/runtime identice.
  Verificare istorică prin reviziile explicite d8694d0 și f3f1f08, fără modificarea
  vechilor protocoale. Toate rapoartele reproductibile byte-for-byte offline.
- Audit independent al celor321 receipts confirmă matricea,57/129, baseline-ul
  constant noun și cazurile de POS greșit mascat de altă categorie permisă.

## Artefacte și reproducere

[Plan](../plans/2026-11-08-d1-observed-pos.md),
[comparație](2026-11-08-d1-observed-pos/comparison.csv),
[distribuții native](2026-11-08-d1-observed-pos/native-predictions.csv),
[raport](2026-11-08-d1-observed-pos/report.json),
[sanity checks post-hoc](2026-11-08-d1-observed-pos/posthoc-diagnostics.json),
[verificare](2026-11-08-d1-observed-pos/verification.json),
[protocol](2026-11-08-d1-observed-pos/protocol.json).
Textele brute/requests rămân local în
`/Users/fabian/git/word-rarity-classifier/build/d1/observed-pos-2026-11-08`.
Sanity checks sunt aritmetică derivată din comparație și distribuțiile native;
conțin digestul CSV-ului sursă și nu definesc o regulă ajustată de acceptare.

Din checkout, cu `PYTHONPATH=src` și Python-ul proiectului:

```sh
# Pregătire fără inferență, director nou:
python scripts/prepare_d1_compatibility.py \
  ../usage-comparison-2026-11-08 ../usage-evidence-2026-11-08/package NEW_RUN \
  --observed-pos --baseline ../context-axes-2026-11-08 --baseline-revision d8694d0
# Numai pentru o rulare nouă autorizată;321 cereri secvențiale:
python scripts/run_d1_score_experiment.py NEW_RUN
# Regenerare offline, fără model:
python scripts/compare_d1_compatibility.py ../observed-pos-2026-11-08 NEW_REPORT
```

După schimbarea implementării, replay acceptă `--implementation-revision` cu
revizia explicită al cărei cod corespunde digesturilor înghețate; nu ignoră hash-uri.
