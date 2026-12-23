# Riscul de nivel 5 la reducerea 4→3

**Păstrăm scorurile.** Din [selecția FineWeb ≥1/milion](../2026-12-23-ppm/README.md)
rămân 1.605 forme după excluderea celor 200 protejate și a zece rețineri
din cele 1.615 expuse inițial în inventarul automat. Nicio etichetă
umană în lot. Un 5 real ar trece de la eroare de un nivel la două.

| [Semnale pe formă](results/groups.csv) | Forme | Procent |
|---|---:|---:|
| Fără predicție de raritate disponibilă | 1.177 | 73,3% |
| Cel puțin un 5 | 45 | 2,8% |
| Maxim 4, inclusiv cel puțin un 4 | 234 | 14,6% |
| Toate predicțiile disponibile ≤3 | 149 | 9,3% |

[Toate formele](results/forms.csv) · [Cele 45 de semnale](results/flags.csv) ·
[Acoperire pe variantă](results/coverage.csv) · [Controale](results/controls.csv)

## Acoperire și dezacorduri

- Nemotron acoperă 414 forme (25,8%). Campania parțială fără definiții
  acoperă 311, experimentul strict 46 cu definiții și șase controale,
  minimal 115 și dictionary 78. Intersecții între variante. Cinci
  rezultate reutilizate din controale sunt numărate o singură dată.
  Campania parțială nu este un eșantion aleator.
- GPT și D1 acoperă aceleași 17 (1,1%). Doar finisaj, gafa și rima
  au toate cele trei familii. 428 de forme au cel puțin o sursă.
  Niciuna dintre cele 149 cu maxim 3 nu are toate trei. 32 dintre
  acestea au deja rezerve de grafie/POS, iar 117 au doar o familie.
- Nemotron semnalează 39 de forme. 35 provin exclusiv din dictionary,
  rulat selectiv după minimal=4. Alte trei provin doar din campania
  parțială (bleumarin, mapamond, salvamont). „Citarea” are două
  predicții 5 de la același model.
- D1 Choice dă 5 la degresat, gafa, mizat, saten și sedentarism.
  La gafa, Nemotron și GPT dau 2. Noul dă 5 la ortopedic. GPT și D1 Score nu dau niciun 5.
  Nicio formă nu primește 5 de la două familii independente.

## Cât protejează absența unui 5

Cele 45 sunt alerte, nu o estimare a numărului de erori. Nu extrapolăm
la cele 1.177 fără date. Pe cele 60 de controale istorice cu sensuri
eligibile, minimal + dictionary identifică 8/14 cazuri reale de 5 pe
pilot și 1/1 pe lotul de risc. Dintre cele 12 alerte, nouă sunt 5
și trei sunt 4. Rezultatul este identic dacă dictionary se consultă
doar la minimal=4. Au scăpat abietacee, bromocet, cașerare, eolit,
iț și sericină. La trei dintre ele minimal a dat chiar 3.

Acest test verifică doar detectorul Nemotron, pe altă selecție.
Niciun 5 real nu trecea pragul FineWeb în experimentul pe 150/50.
Nu putem estima rata de regresie specifică celor 1.605. Păstrăm
protecțiile și suspendăm aplicarea. Următoarea analiză globală poate
viza cele 19 grafii concurente, cu erori cunoscute în controale.

## Reproducere offline

Scriptul reproduce selecția și verifică arhivele CSV prin SHA-256,
grafia exactă și ID-urile de cercetare. Pentru cele 556 de răspunsuri
Nemotron verifică cererea, distribuția, numărul de tokeni și mediana
salvată. max_nemotron_p5 este maximul brut pe variante, fără calibrare.
Scorurile GPT și D1 provin din comparația pe 1.000, cu verificare
suplimentară a GPT în fișierul de intrare. Excludem sarcinile de
compatibilitate semantică și POS. Câmp gol înseamnă predicție absentă.

Din proiect, archive indică directorul privat build/d1.

```sh
set -e
r=docs/research/2026-12-23-risk-1605
dest=$(mktemp -d)
python3 "$r/run.py" "$archive" "$dest"
diff -qr "$r/results" "$dest"
```
