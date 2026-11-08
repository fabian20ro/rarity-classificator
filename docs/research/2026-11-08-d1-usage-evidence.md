# Dovezi de uz — audit offline, 200 de forme

2026-11-08. Pachet complet, CSV-first, fără D1, evaluări umane noi, scoruri noi,
modificări DB sau descărcări. Scorurile existente nu intră în pachet.

## Acoperire observată

| Lot | Forme | wordfreq pozitiv | FineWeb pozitiv | CoRoLa pozitiv | Oricare pozitiv | Context eligibil |
|---|---:|---:|---:|---:|---:|---:|
| Pilot | 150 | 101 | 125 | 144 | 144 | 84 |
| Lot dificil | 50 | 5 | 41 | 49 | 49 | 7 |
| Total | 200 | 106 | 166 | 193 | 193 | 91 |

**200/200 rânduri exportate**, inclusiv absențele. 193/200 au o apariție numerică;
aceasta nu confirmă sensul, POS-ul sau familiaritatea. Wordfreq absent = valoare
cenzurată/neobservată în lista disponibilă, nu frecvență reală zero și nu nivel5.
Zero FineWeb/CoRoLa descrie doar eșantionul/lista existente.

Șapte forme fără frecvență pozitivă în toate cele trei surse: aalenian, briofită,
eolit, păpușire, sferoidizare, ștrecui, înduioși. Nu le atribuim automat un scor.

## Context și sens

FineWeb: 321 fragmente pentru166 forme. Audit offline, fără etichetele de raritate:
**153 eligibile,97 respinse,71 neclare**. Din153,141 pentru84 forme din150;
12 pentru7 forme din50. Filtrele automate nu au eliminat suplimentar fragmente
în acest lot; deduplicarea/tokenul/hostul sunt testate cu cazuri sintetice.

- `ata`: ambele fragmente folosesc ață fără diacritice, nu varianta lui atu.
- `otel`: ambele folosesc oțel fără diacritice, nu varianta lui hotel.
- `carter`: nume de persoane; `pustnici`: substantiv plural, în timp ce setul
  lexical înghețat acoperă verbul. Respingeri raportate la setul furnizat;
  nu afirmăm că POS-ul respins nu există în limba română.
- `stolnic`: titlu istoric eligibil; denumire comercială exclusă. Registrul vechi,
  tehnic sau vulgar nu este singur motiv de respingere.
- Text SEO, traducere deteriorată, cuvinte-cheie și OCR: păstrate în audit,
  excluse din contextele pentru model. Nu deducem că toate aparițiile sunt defecte.
- Revizuire suplimentară: două contexte „mai ales” corectate la
  `adverb în locuțiune`; „cât despre…” mutat la neclar, sensul locuțiunii lipsind
  din definițiile locale furnizate. Corecții de audit, nu de scor.

**57 forme fără nicio definiție locală**:19/150 și38/50. Definiții lipsă pentru
cel puțin un POS:27/150 și38/50. De aceea fragmente aparent clare, inclusiv
pentru forme familiare, pot rămâne neclare în acest contract conservator.
Nu inventăm sensuri și nu cerem alte evaluări utilizatorului.

Auditul semantic rămâne o judecată, nu adevăr lingvistic certificat. Validarea
programatică poate impune POS susținut, token și proveniență, dar nu poate demonstra
că sensul unui fragment este cel potrivit. Cele două fragmente păstrate sunt
primii martori, nu eșantion aleator; procentele de mai sus **nu estimează precizia
corpusului**. Casefold elimină indiciul majusculelor pentru nume proprii.

## Surse și limite

- wordfreq3.1.1, `ro/best`, exportul existent. Lookup NFC/cedilă→virgulă/casefold,
  fără eliminarea diacriticelor sau lematizare.
- FineWeb2, revizia `af9c13333eb981300149d5ca60a8e9d659b276b9`:
 35.932.359 tokeni,70.255 documente primare din100.000 examinate.
 2020–2024 sunt ani de crawl, nu de publicare. Count/docs/hosts descriu toate
 utilizările suprafeței; nu sunt filtrate după sensul acceptat. Frecvența goală
 pentru count0 din CSV-ul sursă este normalizată matematic la0, cu status
 `unobserved` păstrat. Cel mult două fragmente disponibile/formă.
- CoRoLa: numitor637.764.339, suma listei publicate filtrate; nu întreg corpusul.
 Nu există local număr de documente/hosturi ori concordanțe; exportate ca
 indisponibile, nu zero. Sursa înregistrată: Vasile Păiș2022,
 DOI10.5281/zenodo.7091535, `corola_word_freq_all_lowercase.tsv`,
 CC-BY-NC-ND-4.0. Pachetul derivat rămâne local, pentru cercetarea necomercială
 deja acceptată; aici publicăm numai cod/teste și raport agregat.
- Numitorii rămân separați; sursele se pot suprapune. Două corpusuri pozitive
 nu sunt automat două confirmări independente.

## Artefacte locale și regenerare

Director:
`/Users/fabian/git/word-rarity-classifier/build/d1/usage-evidence-2026-11-08/`

- `inputs-reviewed/`: identități/cohorte, manifest, lexical.csv și reviews.csv.
- `package/evidence.csv`:200 rânduri, frecvențe/statusuri/acoperire contexte.
- `package/contexts.csv`: toate321 fragmente, URL/an, SHA document și SHA fragment
  distincte, POS/decizie/motiv/excludere.
- `package/prompt-evidence.jsonl`: numai identitate, lexical, frecvențe, contexte
  eligibile și limite; fără scoruri/etichete umane ori predicții anterioare.
- `package/source-provenance.json`, `manifest.json`: hash-uri surse/cod/output,
  versiuni și limite. `coverage.json`: agregate150/50.
- `audit.py`, `verification.json`, `review-corrections.json`: verificare separată
  și istoricul celor trei corecții de audit. `draft-package/` și `inputs/`
  păstrează prima trecere; **pachetul final este `package/`**.

Din checkout-ul codului, cu mediul Python al proiectului:

```sh
D1_ARTIFACTS=/Users/fabian/git/word-rarity-classifier/build/d1
python scripts/run_usage_evidence.py \
  "$D1_ARTIFACTS/usage-evidence-2026-11-08/inputs-reviewed" \
  "$D1_ARTIFACTS/offline-wordfreq-2026-10-24/inventory-frequencies.csv" \
  "$D1_ARTIFACTS/fineweb-2026-10-26/source" \
  "$D1_ARTIFACTS/corola-2026-10-28/source" \
  "$D1_ARTIFACTS/usage-evidence-2026-11-08/regenerated"
```

Outputul trebuie să fie nou. Sursele sunt validate înainte de publicare și
reverificate la final; scriere temporară + rename. CLI blochează rețeaua,
subprocesele și conexiunile DB. Reexecuția consumă deciziile de audit salvate,
nu recere judecăți semantice și nu cheamă un model.

## Verificare

TDD:13 teste noi la interfața CSV. Cazuri normale, lipsuri, token vs substring,
diacritice prin perechea ata/ață, POS/definiție absentă, audit incomplet, duplicate
fragment/host, hash/count/numitor/identitate invalide, scoruri interzise în input,
output existent, surse imuabile și replay. Lexical complet păstrat în pachet.

Suită completă cu guard offline: **1101passed,78skipped,479subtests**; Ruff PASS.
Verificare independentă pe date:200 identități, frecvențe wordfreq identice cu
features înghețate, numărători brute/numitori neschimbați,321 martori/review-uri
legați prin hash, lipsa scorurilor din schemă, numai contexte eligibile,
15 fișiere input intacte. Toate șase artefactele identice byte-for-byte la replay.
[Acoperire](2026-11-08-d1-usage-evidence/coverage.json),
[verificare](2026-11-08-d1-usage-evidence/verification.json).

## Recomandare

Pachetul permite un experiment controlat; **nu demonstrează încă un câștig D1**.
Prioritate frecvențelor și dispersiei documente/hosturi: acoperire193/200.
Contextele: braț separat, cu lipsuri explicite;7/50 este prea puțin pentru a
promite remedierea lotului dificil. Nicio promovare de scoruri în această etapă.

Înaintea rulării viitoare: serializer/prompt fix, delimitarea datelor brute,
verificarea bugetului de context fără trunchiere tăcută. Pachetul JSONL are
660KB aproximativ; cea mai mare fișă aproximativ18,5k caractere, înainte de prompt.
Repararea lacunelor lexicale se poate face din sursele locale existente, cu
proveniență; nu necesită scoruri noi, dar este un pas separat.

Apoi comparație fixată înaintea rezultatelor: A lexical existent;
B A+frecvențe/dispersie; C B+fragmente eligibile. Aceleași forme, parametri și
regulă a formei exacte prin cel mai familiar sens valid. Fără scoruri în prompt;
apeluri secvențiale numai într-o etapă autorizată ulterior. Raport150/50 separat,
erori≥2/exces/MAE și1/4/5, erori evitate/introduse, subset cu/fără contexte.
Comparatoare baseline și D1 existent. Fără ajustări pe50; ambele loturi au fost
explorate repetat, deci rezultatul nu devine validare independentă.
