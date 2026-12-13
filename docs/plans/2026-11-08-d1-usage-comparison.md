# D1: lexical, frecvențe/dispersie, contexte — protocol

2026-11-08. Protocol înainte de inferență; interfețele CSV/transport/comparație
confirmate anterior. TDD la aceste limite, fără alte evaluări sau DB.

- A: lexical corectat existent; B: A+wordfreq/FineWeb/CoRoLa și dispersie FineWeb;
  C: B+contexte eligibile. Aceleași instrucțiuni/rubrică în toate brațele.
- C identic cu B pentru forme fără contexte. Fără URL/hash/motive de audit în
  model; păstrate în proveniență. Nu transformăm counts brute în counts pe sens.
- Folosim rubrica Score existentă și decoderul median nativ, fără fit/calibrare.
  A proaspăt, nu A istoric cu alte dovezi. Nicio etichetă sau predicție în prompt.
- 600 apeluri maximum,200 forme×3; secvențial,parallel1. Ordine fixă de blocuri:
 150/A,50/B,150/C,50/A,150/B,50/C. Checkpoint per formă; stop la eșec/evicție.
- Pachet/protocol/cod/model pin prin hash. Memorie verificată înainte de load
  și fiecare apel; Qwen poate fi descărcat conform acordului existent; nu întrerupem
  generatorul activ. În final descărcăm numai D1 încărcat de această rulare.
- Context16384 ca anterior. Preflight pe payloadurile complete, cu consumul nativ
  salvat al acelorași dovezi lexicale, plus plafon conservator pentru adaosuri și
  rezervă; raportăm consumul nativ observat. Fără trunchiere.
- Evaluare offline după inferență: A/B/C,baseline,constant3,D1 istoric;150/50
  separat. Erori≥2,exces,MAE,distribuții,true1/4/5,cu/fără context/wordfreq;
  B−A,C−B,C−A și baseline: erori evitate/introduse.
- Gate exploratoriu față de A și separat baseline: fără regresie severe/exces
  în ambele loturi, global și true1/4/5; câștig strict global într-un lot.
  Subset gol=necunoscut, nu succes. Nicio promovare automată.
- Cele50 sunt selectate pentru dificultate; ambele loturi au fost explorate.
  Nici această comparație nu produce o estimare independentă pentru inventar.

## Executat și verificat

- [x] Collector CSV pentru pachetul de uz; reutilizează D1Scorer/run_campaign.
  Nicio modificare în decoder sau Step5/upload. Validare înainte de HTTP,
  inputuri fără etichete, receipts/CSV și reluare strictă.
- [x] Runner parametrizat explicit usage-v1; calea v2 păstrată. Pregătire
  reproductibilă, fără referințe,600 tentative maximum, aceeași întrebare A/B/C.
- [x]17 teste noi/regresii;1118passed,78skipped,479subtests; Ruff PASS.
- [x]600/600 apeluri reușite, strict secvențiale, zero retries. Qwen descărcat
  de5 ori conform acordului anterior; D1 propriu descărcat după rulare.
- [x]RAM aproximată22,42GiB înainte de load, minim13,57GiB; tokeni observați
  maxim6759, sub plafonul conservator10332 și context16384. Fără trunchiere.
- [x]229 inputuri protejate intacte; audit independent payload/probabilități,
  metrici și straturi/control istoric.109 intrări B/C identice →109 distribuții
  și niveluri identice. Referințele citite numai în analiza de după inferență.
- [x][Rezultate și regenerare](../research/2026-11-08-d1-usage-comparison.md).

Erori≥2 pe150/50: baseline11/13; D1 istoric43/7; constant3 73/6;
A60/6; B58/5; C56/5. B−A evită8/1 și introduce6/0; C−B evită3/0 și
introduce1/0. C are43/51 erori severe la true1 pe150 (A40,baseline3),
12/22 la true5 pe150 și4/6 pe50 (baseline3 și1).
Gate A FAIL, gate baseline FAIL. Subsetul50:true1 nu are suport și rămâne
netestat; criteriile calculate pe celelalte subseturi eșuează oricum.

## Rămâne / decizie

1. Păstrăm baseline și scorurile umane; fără extinderea acestor prompturi
   la1.000/inventar sau promovare. Nicio modificare DB.
2. Următorul experiment propus: diagnostic mic, controlat, al reprezentării
   numerice — aceleași informații în rate per milion/dispersie clară și lipsuri
   explicite; fără praguri învățate din etichete. Nu presupunem deja un câștig.
3. Verificare monotonă pe dovezi sintetice coerente, fără etichete umane noi,
   pentru a afla dacă D1 interpretează util frecvențele. Test comportamental,
   nu evaluare de acuratețe. Rulează numai într-o etapă autorizată ulterior.
4. Dacă diagnosticul justifică, comparație nouă200 cu control explicit,
   true1/true5 și erori introduse; fără reglaje pe50. Eventuala compactare
   lexicală păstrează toate POS/sensurile/restricțiile și proveniența.
5. D1 simplu rămâne amânat. Nu s-au făcut inferențe după bugetul de600.

2026-11-08: [Diagnosticul numeric executat](2026-11-08-d1-numeric-diagnostic.md),
144 apeluri fără etichete. PPM nu trece gate-ul de monotonie/sensibilitate:
9/24 abateri CDF materiale pe frecvență, numai2/12 forme receptive; dispersie0/12.
Nu lansăm altă comparație200 pentru acest format. Baseline/scoruri umane intacte.
