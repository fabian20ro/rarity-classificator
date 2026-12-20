# Nemotron Score · pilot secvențial · 2026-12-20

## Grafia exactă și POS

În loc.txt la liniile 42338–42339 apar „mânca” T 1 și „mânc'a” VT 11.
După eliminarea accentului grafic LOC, ambele indică forma 118802,
tip V în inventar. [Paradigmele dexonline](https://dexonline.ro/intrare/m%C3%A2nca/32462)
indică verb tranzitiv, inclusiv VT11. Folosim acest POS confirmat doar
pentru combinația exactă de formă, ID, tip și coduri. Semnificația generală
a lui T rămâne nedeterminată. Nu îl echivalăm global cu VT.
Manifestul din #137 rămâne reproductibil fără opțiunea de reconciliere.

## Inventar și pilot

[Manifest](report.json) · [Rezultate pe forme](pilot.csv).
75.147 de forme, 77.698 de ID-uri. Cele 200 protejate și 430 de controale
identice din arhivă sunt excluse din cererile noi. Singura schimbare de
conținut față de #137 este „mânca” (622 tokeni înainte de încadrare).
Nicio definiție, etichetă de audit sau predicție de referință în cereri.

Am înghețat manifestul în 92a0698. Primele zece cereri în ordinea
descrescătoare a lungimii, cu ordinea registrului la egalitate.
Un singur model local, paralelism 1, context și ambele loturi 4096.
10 răspunsuri valide, 739–741 tokeni fiecare, exact estimarea +106.
11,602 s între primul start și ultimul răspuns, fără suprapuneri.
Verificarea fără model a regenerat scores.csv identic, SHA-256
543c86488e91eccdd5d783d463c1acc7ef9091b0bbd813f4574bc0331f50ea5d.

Compararea ulterioară cu baseline-ul înghețat din candidate.csv arată
3 egalități, 4 diferențe de un nivel și 3 de două niveluri. „paște” și
„comis” trec de la 2 la 4, „roi” de la 3 la 1. Selecția după lungime
testează execuția. Nu avem etichete de referință pentru acuratețe.
Rămân 74.507 cereri, aproximativ 24 ore la ritmul măsurat, fără pauze,
reîncărcări sau concurență externă.

## Operare

Directorul privat este build/d1/nemotron-serial-2026-12-20. Din rădăcina
proiectului, archive indică build/d1. Pentru regenerare într-un director
nou, folosiți [contorul de vocabular](../2026-12-18-nemotron-strict/README.md)
și același GGUF Q8_0. Păstrați manifestul din Git ca referință.

```sh
export PYTHONPATH=src
dir=docs/research/2026-12-20-nemotron-serial
work="$archive/nemotron-serial-2026-12-20"
python "$dir/run.py" "$work/staged" "$work/campaign" check-pilot
tmp=$(mktemp -d)
python "$dir/stage.py" "$archive" "$counter" "$gguf" "$tmp/staged"
diff "$dir/report.json" "$tmp/staged/report.json"
```

Modurile pilot și run sunt singurele cu inferență. Pilot limitează
selecția la zece. Pentru campania completă folosiți run în același
director campaign, apoi verify offline. Verificarea pilotului se face
înainte de extindere. Modul implicit verify cere toate răspunsurile.
Cele 430 de controale istorice rămân separat în arhiva indicată de
registru. CSV-ul executorului conține doar cererile din seria nouă.

Blocare exclusivă pe directorul campaniei. Un răspuns validat se scrie
în fișier temporar, urmat de fsync și redenumire atomică. La reluare,
executorul verifică manifestul, ordinea, cererile, timpii și distribuțiile
salvate înainte să continue. Un gol între salvări sau un răspuns invalid
oprește seria. După o oprire brutală, relansați același mod. O cerere
întreruptă înainte de salvare poate fi repetată. Fișierele JSON sunt
sursa durabilă. CSV-ul se reconstruiește la final sau la Ctrl+C.
La o eroare de transport verificați serverul înainte de reluare.
Nu se face retry automat, încărcare automată sau upload.
