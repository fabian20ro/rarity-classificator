# Dovezi de uz pentru cele200 de forme — pregătire offline

2026-11-08. Interfața CSV convenită, fără model, etichete noi sau DB.

## Contract fixat înainte de export

Inputuri: inventar200 proiectat din lotul v3 (numai ID/formă/cohortă), dovezi
lexicale corectate, exportul wordfreq existent, pachetele FineWeb și CoRoLa cu
manifest, decizii de audit pentru fiecare fragment. Fără scoruri în datele pentru
model. Codul nu citește referințele umane și nu calculează raritate.

Output local: evidence.csv complet200, contexts.csv cu fiecare martor și decizie,
prompt-evidence.jsonl numai cu câmpuri permise și contexte eligibile, coverage.json,
source-provenance.json și manifest cu hash-uri. Datele CoRoLa/fragmentele rămân
workspace-local, în regimul cercetării necomerciale deja acceptat; în repo codul,
testele și raportul agregat, fără redistribuirea pachetului de surse.

- Normalizare surse: NFC, cedilă→virgulă, casefold; fără eliminarea diacriticelor,
  lematizare sau înlocuirea formei. Verificăm ID și grafie între surse.
- wordfreq: valori pozitive existente; lipsă=cenzurat/neobservat în listă, nu0real.
- FineWeb: count/docs/hosts, token denominator separat;2020–2024 sunt ani de crawl,
  nu de publicare; contextele sunt casefolded, maximum2 păstrate/formă.
- CoRoLa: count și numitorul listei filtrate; document_count și contexte indisponibile,
  nu zero. Nu combinăm numărătorii și nu presupunem independența corpusurilor.
- Counts descriu suprafața, nu sensul/POS valid. Auditul a două fragmente nu permite
  corectarea frecvenței totale sau estimarea preciziei tuturor aparițiilor.
- Fiecare fragment primește eligible/rejected/unresolved, motiv și POS observat.
  Eligible doar dacă sensul/POS admis și utilizarea românească coerentă sunt clare;
  nume proprii, diacritice pierdute, alte POS, keyword/SEO sau sens nesigur se separă.
  Nu respingem automat domeniul specializat, registrul vechi sau limbajul vulgar.
- Verificare deterministă a tokenului exact; document SHA diferit de snippet SHA;
  deduplicare de fragment normalizat și maximum un martor/host/formă.
  Maximum3 contexte cerute, dar sursa păstrează cel mult2; nu inventăm al treilea.
- Audit semantic făcut offline pe fragmente, fără scoruri umane sau cerere către
  utilizator; eligibilitatea este o judecată de audit, nu o garanție lingvistică.

## Pași

1. TDD la seam CSV: completitudine, lipsuri distincte, anti-leakage, token/diacritice,
   audit obligatoriu, POS, duplicate, hash-uri și fail-closed.
2. Audit al tuturor celor321 fragmente existente; fără selecție după scoruri.
3. Export și verificare independentă; raportarea acoperirii numerice, a martorilor
   disponibili și a martorilor eligibili separat150/50.
4. Actualizare recomandare. Fără lansarea experimentelor D1 în această etapă.

## Executat

- [x]13 teste TDD la interfața CSV; export offline reutilizabil, fail-closed,
  verificarea tuturor surselor prin manifest, fără suprascriere.
- [x]200 forme exportate,150/50 separate. Wordfreq106, FineWeb166, CoRoLa193;
 193 cu cel puțin o frecvență pozitivă. Toate absențele păstrate explicit.
- [x]321 fragmente auditate; după revizuire153 eligibile pentru91 forme,
 97 respinse,71 neclare. Contexte eligibile84/150 și7/50.
- [x]Corecții de audit: „mai ales” → adverb în locuțiune (două fragmente),
 „cât despre…” → neclar, sens local absent. Nicio schimbare de scor.
- [x]Definiții absente complet19/150 și38/50; POS fără definiții27/150 și38/50.
- [x]1101passed,78skipped,479subtests; Ruff; audit independent;15 inputuri intacte;
 toate șase artefactele identice la replay. Model neîncărcat, DB neatinsă.
- [x][Raport, limite și regenerare](../research/2026-11-08-d1-usage-evidence.md).

## Rămâne / pasul următor

1. Păstrăm baseline și toate scorurile umane. Nicio promovare din acest audit.
2. Pregătim prompt/serializer pentru comparația A lexical, B A+frecvențe/dispersie,
   C B+contexte eligibile. Prioritate B:193/200 acoperire numerică; nu promitem
   câștig din C, cu numai7/50 forme dificile având martor eligibil.
3. Verificăm lungimea promptului, păstrând POS/sensuri/restricții și lipsurile
   explicite. JSONL este pachet de dovezi, nu prompt final deja verificat în D1.
4. Lacunele lexicale pot fi completate din surse locale, cu proveniență, într-un
   pas separat; fără noi scoruri cerute utilizatorului. Nu acceptăm un context
   doar pentru că forma pare familiară.
5. Rulare D1 doar într-o etapă autorizată ulterior; secvențial, aceeași configurație,
   fără scoruri în prompt.150/50 separat,≥2/exces/MAE și1/4/5, control baseline/nativ,
   cu/fără contexte, erori evitate/introduse. Fără reglaje pe50; lot exploratoriu,
   nu validare independentă. Nicio încărcare sau rulare D1 în etapa curentă.

2026-11-08: [Comparația A/B/C executată](2026-11-08-d1-usage-comparison.md)
în etapa autorizată următoare:600 apeluri secvențiale. Erori≥2 A60/6,B58/5,C56/5
pe150/50; baseline11/13. Regresia true1 împiedică acceptarea, true5 rămâne slab.
Pachetul de dovezi neschimbat; nicio promovare sau modificare DB.
