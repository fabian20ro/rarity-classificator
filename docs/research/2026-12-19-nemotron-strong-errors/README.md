# Acceptările false Nemotron la ≥90% · 2026-12-19

Din [156 de ocurențe](../2026-12-19-nemotron-transfer-156/README.md),
69 au primit un sens cu probabilitate ≥90%. Auditul anterior considera
62 eligibile și 7 respinse. În subsetul de 120 fără site-uri comune cu
pilotul, rămân 45 eligibile și 6 respinse. Doar „sexual” iese din acest subset.

**Toate cele șapte motive consemnate privesc incoerența fragmentului.**
[Întrebarea](../../../src/classificator/evaluation/d1_sense.py) cere
„neclar” când incoerența împiedică identificarea sensului. Un grup local
de cuvinte poate sugera un sens chiar într-un text inutilizabil ca dovadă.
Nu avem etichete de referință pentru alegerea între sensuri.

## Cele șapte ocurențe, șase forme

S indică poziția în lista originală, începând de la 1. Fracția arată
câți candidați au trecut verificările structurale din totalul oferit.
Ultima coloană rezumă motivele existente. D1 indică alegerea fără prag.

| Formă · ID | Nemotron | D1 | Compatibili | Analiză și sens ales | Motivul respingerii |
|---|---:|---|---:|---|---|
| sexual · 51fdc5 | S1 · 99,05% | S1 | 1/2 | ADJ referitor la sex | traducere medicală incoerentă |
| caz · 53ccb3 | S5 · 91,47% | S7 | 10/10 | NOUN eveniment sau întâmplare. Masculin la singular compatibil cu neutrul lexical | traducere deteriorată, CV și ceas |
| rănire · 5dcde7 | S1 · 99,50% | S1 | 1/1 | NOUN feminin, acțiune sau rezultat | sintagme medicale lipite |
| rănire · 5fee7e | S1 · 97,25% | S1 | 1/1 | NOUN feminin, același sens | listă SEO medicală fragmentară |
| an · 630c1d | S6 · 99,36% | niciunul | 20/22 | NOUN masculin, anul curent. „în acest an” diferă de formula lexicală „anul acesta” | dietă, stilou și medicamente fără legătură |
| tău · 727a33 | S17 · 96,68% | niciunul | 8/22 | DET posesiv, persoana a II-a, relație cu interlocutorul | traducere coruptă despre medic și consum |
| modul · d68067 | S14 · 99,26% | niciunul | 18/18 | NOUN articulat din „mod”, manieră sau procedeu | traducere incoerentă despre procuror, dietă și avion |

Grafia coincide literal la limitele ocurenței, inclusiv ă unde apare
în text. Toate șapte sunt la singular, cu POS compatibil. Sensurile alese
au câmpurile de gramatică, restricție de număr și etichete de uz goale.
Pentru „modul”, articularea cerută în descrierea POS coincide cu analiza.
Verificarea automată acoperă POS și numărul explicit. Nu validează
expresii, acordul complet sau adecvarea semantică.

## Costul filtrelor aplicate separat după pragul de 90%

În fiecare celulă, acceptări false eliminate / eligibile pierdute.

| Filtru | 156 | 120 |
|---|---:|---:|
| Grafie literală | 0/0 | 0/0 |
| Elimină sensul selectat dacă este exclus structural | 0/3 | 0/2 |
| Cere statut candidate inclusiv pentru POS incert | 0/4 | 0/2 |
| Cere semnal de limbă română | 0/2 | 0/2 |
| Elimină fragmentele cu alerte de suprafață | 0/0 | 0/0 |
| Ridică pragul la 99% | 3/31 | 3/25 |

„transportat”, „rasă” și „crescut” au conflict POS, „ai” are POS incert.
Eligibilitatea acestor contexte nu garantează că sensurile selectate sunt bune.

Patru erori provin de pe același site. Cele două documente pentru „rănire”
provin de pe site-uri distincte și repetă același identificator de sens,
singurul oferit. Nici confirmarea între site-uri nu garantează coerența.
Nu derivăm o listă de blocare din aceste exemple.

## Reproducere offline

Din rădăcina proiectului, cu un director de ieșire inexistent:

```sh
PYTHONPATH=src python docs/research/2026-12-19-nemotron-strong-errors/audit.py /tmp/strong-votes
```

[Toate voturile](results/votes.csv) și [erorile](results/errors.csv)
leagă alegerea de ocurență și de amprenta sensului din links.csv.
Opțional, adaugă drept ultim argument directorul care conține arhivele
usage-evidence-2026-11-08 și occurrence-sense-2026-11-09. Verifică și
cererile originale, candidații în ordine, textul la pozițiile salvate,
deciziile și distribuția pe site-uri. Motivele au fost consultate local.
CSV-urile publice omit fragmentele și adresele sursă.
