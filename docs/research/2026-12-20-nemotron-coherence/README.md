# Coerența fragmentelor · 2026-12-20

Protocol exploratoriu stabilit după #136, înaintea calculului pe lot.
Folosim doar textul celor 156 de contexte. Separăm trei indicii simple.

- Repetiție locală. O pereche de cuvinte consecutive se repetă cel puțin
  o dată în fragment.
- Discontinuitate. Două propoziții vecine cu minimum trei cuvinte de
  cel puțin patru litere fiecare, fără niciun prefix comun de patru litere
  între aceste cuvinte. Separare la punct, semne de întrebare sau
  exclamare și linii noi. Ignorăm diferențele de majuscule.
- Fragmentare. Două sau mai multe segmente interioare de cel mult trei
  cuvinte, delimitate la fel. Marginile decupate nu contează.

Comparăm fiecare indiciu, reuniunea și prezența a cel puțin două indicii.
Fără ajustarea pragurilor. Evaluăm atât toate alegerile de sens cât și
subsetul la minimum 90%. Raportăm separat cele 120 fără site-uri comune
cu pilotul și lotul de 156 după scoaterea site-ului dominant din #136.
Identitatea sursei și deciziile existente intervin doar la raportare.

## Rezultate

[Indiciile publice](signals.csv) și [toate comparațiile](results.csv).
Dintre cele 156, auditul precedent acceptase 126 și respinsese 30.
Nemotron a selectat un sens pentru 121 eligibile și 17 respinse.
Cele 18 abțineri rămân neschimbate. La ≥90% rămân 62 eligibile și 7
respinse înaintea filtrelor. În tabel fiecare pereche reprezintă erori
eliminate / acceptări corecte pierdute față de același prag.

| Filtru | 156 | 156 ≥90% | 120 | 120 ≥90% | Fără site-ul dominant (150) | Aceleași 150 ≥90% |
|---|---:|---:|---:|---:|---:|---:|
| Repetiție | 3/26 | 0/16 | 2/19 | 0/11 | 3/26 | 0/16 |
| Discontinuitate | 9/63 | 2/30 | 8/47 | 2/20 | 6/63 | 0/30 |
| Fragmentare | 0/6 | 0/3 | 0/5 | 0/3 | 0/6 | 0/3 |
| Oricare | 11/81 | 2/43 | 9/61 | 2/30 | 8/81 | 0/43 |
| Minimum două | 1/12 | 0/6 | 1/9 | 0/4 | 1/12 | 0/6 |

Doar discontinuitatea prinde erori la ≥90%. Precizia scade de la
62/69 (89,9%) la 32/37 (86,5%). Fără site-ul dominant, ambele câștiguri
dispar. Lipsa unui prefix comun între două propoziții este frecventă
și în texte eligibile. Nu folosim filtrele pentru respingere automată.
Subseturile se suprapun. Lotul de 150 de aici exclude șase contexte
și nu reprezintă pilotul de 150 de cuvinte.

## Reproducere

Din rădăcina proiectului, cu mediul Python al proiectului și archive
setat la directorul local build/d1. Reluarea publică necesită doar primele
patru comenzi. Proiecția privată folosește exclusiv arhiva verificată.

```sh
export PYTHONPATH=src
dir=docs/research/2026-12-20-nemotron-coherence
work=$(mktemp -d)
python "$dir/coherence.py" "$work/results.csv" && diff "$dir/results.csv" "$work/results.csv"
python "$dir/coherence.py" "$archive" "$work/signals.csv" && diff "$dir/signals.csv" "$work/signals.csv"
```

## Pregătirea inventarului pentru Nemotron Score

[Manifest](report.json). Primul experiment propus este un control uniform
cu toate POS-urile LOC, fără definiții sau fragmente. Astfel acoperim și
formele fără dovezi textuale. Întrebarea ro_score și modelul sunt cele
din campania strictă. Alegerea unui sens prin Choice este o sarcină separată.
Controlul nu aplică regula 4 → 3 și nu înlocuiește scorurile existente.

| Destinație | Forme |
|---|---:|
| Protejate prin evaluări umane | 200 |
| Control identic verificat din 509 controale anterioare | 430 |
| De clarificat înainte de rulare | 1 |
| Cereri noi pregătite | 74.516 |
| Total pentru 77.698 ID-uri | 75.147 |

Cele 79 de controale diferite intră în cererile noi. De exemplu,
campania veche putea adăuga POS-ul generic „verb” din definiții la
„verb tranzitiv”. Reutilizăm doar cereri identice verificate în arhivă.
„mânca” are în LOC atât VT cât și T. T lipsește din maparea POS.
Păstrăm forma în registru, fără să inventăm o interpretare. Dacă se
rezolvă, regenerăm și verificăm manifestul înainte de apelul suplimentar.

Registrul privat ledger.csv leagă forma de toate ID-urile și de linia
din requests.jsonl sau de amprenta răspunsului verificat. Nu publicăm
inventarul. Comenzile folosesc contorul compilat conform
[procedurii existente](../2026-12-18-nemotron-strict/README.md) și
fișierul GGUF Q8_0 doar pentru vocabular.

```sh
python "$dir/prepare.py" "$archive" "$counter" "$gguf" "$work/staged"
diff "$dir/report.json" "$work/staged/report.json"
python "$dir/verify.py" "$archive" "$work/staged"
```

Maximum 635 de tokeni înaintea rezervei de 512. Înainte de inferență
adaptăm executorul secvențial la JSONL cu verificarea manifestului,
blocare exclusivă, salvare după fiecare cerere și reluare după digest.
Pilot propus pe cele mai lungi zece cereri, refolosite integral.
Verificăm memoria, modelul, paralelism 1, context și ambele loturi 4096,
probabilitățile și consumul real. Oprim la prima abatere. La ritmul
istoric mixt de 3.853 s pentru 2.277 apeluri ar fi aproximativ 35 ore.
Reestimăm după pilot. Nicio rulare sau promovare automată în acest PR.
