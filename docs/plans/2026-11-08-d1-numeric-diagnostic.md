# D1: reprezentare per milion și monotonie

2026-11-08. Protocol înainte de inferență; interfețele CSV/transport/raport deja
convenite. Fără citirea scorurilor umane, evaluări noi sau DB.

## Design fix

-12 forme,6 din fiecare lot150/50: trei wordfreq pozitive (minim, mediană inferioară,
 maxim; sortare frecvență apoi ID) și trei cenzurate alese după
 SHA256(`d1-numeric-v1:`+ID). Fără selecție după scoruri sau erori.
- Două reprezentări: raw păstrează proporțiile; ppm înlocuiește numai frequency
 cu occurrences_per_million=frequency×1.000.000. Counts/numitori/docs/hosts,
 statusuri/lipsuri și lexical rămân identice. Fără rotunjire deliberată sau bin-uri.
- Șase profiluri ×două reprezentări ×12 forme=144 apeluri maximum:
 observed; frequency_low,mid,frequency_high; dispersion_low,dispersion_high.
 Profilul mid este centrul ambelor axe, apelat o singură dată/reprezentare/formă.
- Sintetic: FineWeb100M tokeni, CoRoLa500M tokeni; rate comune1/10/100ppm,
 counts100/1000/10000 și500/5000/50000. Axa frecvenței fixează docs100/hosts10.
 Axa dispersiei fixează rata10ppm/count1000 FineWeb și schimbă docs/hosts:
 1/1 →100/10 →1000/100. Wordfreq/CoRoLa rămân fixe pe această axă.
- Datele sintetice sunt marcate explicit ipotetice, cu utilizări valide ale formei,
 sens/POS/grafie corecte, text românesc coerent, calitate/perioadă constante.
 Nu intră în inventar/baseline. Numele axelor, low/high și ordinea așteptată
 nu intră în prompt. Contexte noi nu se adaugă; toate POS/sensurile existente rămân.
- Aceeași întrebare/rubrică Score și mediană nativă în toate cazurile. Precizarea
 unităților și a statutului ipotetic este comună. Ordine fixă prin hash a celor12
 blocuri, apeluri secvențiale,parallel1, contexte16384; RAM/model/protecții ca anterior.

## Măsurare fără etichete

La creșterea frecvenței sau dispersiei, familiaritatea nu ar trebui să scadă:
F_high(k)>=F_low(k), k1..4, unde F este CDF-ul rarității. Raportăm separat fiecare
axă/reprezentare,24 perechi adiacente și12 capete de interval; valori per formă.
Toleranță numerică1e-6; abatere CDF materială>0,01. Raportăm și traversarea
CDF-urilor, variația totală, E[nivel], mediana, P(nivel≤2), P(nivel≥4), P5.
Platourile/insensibilitatea sunt separate de monotonie slabă; nu reprezintă succes.

Gate exploratoriu pentru a justifica o altă comparație200: ppm fără inversări de
mediană sau abateri CDF materiale pe ambele axe; cel puțin6/12 forme/axă cu scădere
E[nivel]≥0,1 între capete; nicio axă cu mai multe abateri materiale decât raw.
Acesta este un criteriu comportamental predeclarat, nu validare statistică sau
acuratețe. Observed raw/ppm măsoară sensibilitatea la unitate, nu corectitudinea.
Nicio promovare, reglare pe scorurile umane ori extindere automată.

## Pași

1. TDD pentru conversie/lipsuri, profiluri coerente, izolare axe, receipte/resume,
   schimbări nepermise, raport CDF care detectează inversări ascunse de mediană.
2. Pregătire/manifest/sample/context-budget; verificare înainte de încărcare.
3.144 apeluri secvențiale, apoi audit independent fără etichete; rezultate și plan.

## Executat și verificat

- [x]Proiecție numerică și collector reutilizând D1Scorer/run_campaign; runnerul
  existent primește numeric-v1. Fără duplicarea lifecycle-ului RAM/model.
- [x]CSV sample/protocol/context-budget înghețate înainte de inferență;12 forme
  selectate prin regula fixată. Patru fără definiții locale, lipsuri păstrate.
- [x]TDD pentru unități/missingness, scenarii/axe, crossings ascunse de mediană,
  platouri vs sensibilitate utilă, grid invalid, resume și proveniență la mutația
  sursei în timpul citirii.17 teste noi;1135passed,78skipped,479subtests; Ruff PASS.
- [x]144/144 cereri secvențiale, zero eșecuri/retries. RAM proxy21,05GiB înainte,
  minim10,55GiB; Qwen descărcat de2 ori conform acordului existent; D1 propriu
  descărcat. Maxim6747 tokeni, sub plafon9807 și context16384.
- [x]242 inputuri protejate intacte; verificarea tuturor payloadurilor/receipts,
  audit Decimal independent al distribuțiilor/CDF și selecției fără etichete.
  CSV-uri și raport numeric identice la replay; nicio referință umană citită.
- [x][Raport și regenerare](../research/2026-11-08-d1-numeric-diagnostic.md).

Rezultate raw→ppm:

- Frecvență: abateri CDF materiale10/24→9/24; numerice17/24→22/24;
  inversări mediană1→0; forme receptive0/12→2/12; ΔE între capete+0,0170→−0,0553.
- Dispersie: abateri materiale1/24→0/24, dar forme receptive0/12→0/12;
  ΔE−0,0028→+0,0043. Distribuțiile nu sunt exact plate.
- PPM10→100 crește E[raritate] pentru toate12 formele; medianele sunt neschimbate.
  Observed raw→ppm schimbă doar otel3→2; nu declarăm corectare fără etichete.
- Control post-hoc fără apeluri noi, frecvență+dispersie crescute împreună×10:
  5/12 abateri materiale,3/12 receptive. Nu schimbă gate-ul predeclarat.

## Rămâne / recomandare

1. Gate FAIL; păstrăm baseline și scorurile umane. Fără extinderea formatului
   curent la200/inventar, fără promovare sau DB.
2. Unitățile mai explicite nu asigură un răspuns numeric stabil. Sensibilitatea
   slabă la frecvență cu dispersie fixă nu dovedește singură clasificare greșită;
   acesta rămâne un diagnostic comportamental, nu acuratețe.
3. Recomandăm separarea rolurilor: componenta deterministă gestionează semnalele
   numerice; eventualul pilot D1 următor testează compatibilitatea formei/sensului/
   POS-ului în contextele deja auditate, cu opțiunea neclar și auditul ascuns din
   prompt. Fără noi evaluări umane. Referința de audit este imperfectă, nu gold.
4. Un verdict lexical nu devine direct scor de raritate și nu corectează toate
   counts brute din două fragmente. Nicio integrare automată înainte de validare.
5. D1 simplu rămâne amânat; nicio inferență suplimentară după cele144 cereri.

### Continuare2026-11-08

[Pilotul semantic321 a fost implementat și rulat](2026-11-08-d1-context-compatibility.md).
81% neclar;40/48 acceptări confirmate în audit,4 contrazic respingeri și4 sunt
nerezolvate. Nu promovăm. Recomandarea următoare: descompunerea verdictului în
axe grafie/POS/sens/coerență, cu neclar separat; experiment neexecutat încă.
