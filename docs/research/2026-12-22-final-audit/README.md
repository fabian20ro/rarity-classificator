# Audit final offline · 22 decembrie 2026

**Recomandare — păstrăm politica 2/5/5.** Pe cele 200 de forme, aceasta
reduce erorile de minimum două niveluri de la 24 la 16 față de wordfreq
cu fallback. Rezultatul este retrospectiv. Lotul de 150 a fost folosit
pentru dezvoltare, iar [cele 50](../2026-10-31-review50.md) au fost
selectate pentru risc, inclusiv dezacord cu GPT. Pragurile și prompturile
au fost analizate pe aceleași date. Procentele nu estimează performanța
pe cele 75.147 de forme ale inventarului.

[Metrici pe lot și subgrup](results/metrics.csv) · [Predicții pe formă](results/predictions.csv) · [Erori rămase](results/remaining.csv) · [Surse și SHA-256](results/inputs.json)

## Comparația principală

O singură observație per grafie exactă, cu diacritice. Scorurile umane
servesc exclusiv drept referință. Am exclus din predicții rezultatul
scrierilor în producție. „±1” include și acordurile exacte.

| Metodă | Erori ≥2 pe 150 | Pe 50 | Total | ±1 | Exact |
|---|---:|---:|---:|---:|---:|
| Original, 2 noiembrie | 38 | 13 | 51/200 | 74,5% | 59/200 |
| Wordfreq + fallback | 11 | 13 | 24/200 | 88% | 96/200 |
| D1 Omni 2B Score RO | 41 | 7 | 48/200 | 76% | 58/200 |
| GPT 6.1 Sol low | 3 | 19 | 22/200 | 89% | 83/200 |
| Qwen, acoperire parțială | 5 | 3/12 | 8/162 | 95,1% | 81/162 |
| Nemotron minimal | 13 | 9 | 22/200 | 89% | 88/200 |
| Wordfreq + Nemotron 2/5/5 și protecții | 9 | 7 | 16/200 | 92% | 106/200 |

- Originalul folosește copia identică cu snapshotul dinaintea corecțiilor
  umane. Opt forme aveau scoruri diferite pe POS. Minimul corespunde
  regulii sensului cel mai familiar. Maximul ar produce 54 erori mari.
- Pentru comparația principală, oof folosește predicțiile din afara
  foldului pe 150 și scorurile salvate înainte de evaluare pe 50.
  final_oof păstrează această bază pe cele 140 de forme neeligibile.
  Pentru D1 folosim ro_score_fixed și Score pe 1.000, fără recalibrare.
  Qwen folosește pe pilot setul de dovezi corectat, identic cu GPT.
  Pe cele 162 comune, GPT are 6 erori, Qwen 8, politica finală 11 și
  wordfreq 18. Cele 38 de răspunsuri Qwen absente rămân neobservate.
  Pe lotul de risc, GPT greșește grav la 14 din 15 forme de nivel 4–5.
- Minimal folosește promptul simplu cu informația lexicală disponibilă
  pe toate cele 200. Routed folosește minimal reverificat pe cele 60
  eligibile și baza experimentului pe restul. Experiment și guard3
  reproduc arhiva Nemotron, cu 24 și 16 erori. „idiot” diferă cu un
  nivel între bazele pilotului, ceea ce explică 107 acorduri exacte
  în guard3 față de 106 în final_oof.
- Frozen folosește configurația wordfreq ajustată pe întregul pilot.
  Diferă de experiment la adăugat, ață, liberal, prost și seif.
  Cu aceasta, erorile scad de la 23 la 15, inclusiv 8/150 și 7/50
  după politică. „ață” intră în toleranță. Aceasta este o simulare
  a configurației operaționale, cu avantajul ajustării pe pilot.

## Unde apar diferențele

Din 60 de forme eligibile, politica schimbă 28. Rezolvă 2 erori mari
pe pilot (acrit, zar) și 6 pe lotul de risc (napolitană, polei, rănire,
uituc, urni, țărancă), fără erori mari noi. Comparativ cu originalul,
40 de erori dispar, 5 apar. Protecțiile semantice nu modifică nicio
predicție față de 2/5/5 pe aceste controale. Niciuna dintre cele 55
de excluderi nu se suprapune cu referințele. Nu putem estima separat
beneficiul lor din aceste date.

| Referință | Wordfreq exact | Final exact | Confuzie finală 4↔5 | Erori ≥2 înainte și după |
|---|---:|---:|---:|---:|
| 4 | 28/30 | 22/30 | 3 spre 5 | 2 |
| 5 | 0/28 | 9/28 | 15 spre 4 | 4 |

Din 12 predicții de nivel 5, nouă sunt corecte. Fonem, paharnic și
stenodactilograf sunt 4. Alte trei forme de 4 coboară la 3. Câștigul
net pe 4/5 este de trei acorduri exacte. Toate cele opt erori mari
rezolvate sunt în afara grupului 4/5.

## Următorul experiment

14 din 16 erori mari rămân în afara selecției. Zece au frecvență.
Dintre acestea, grafiile concurente au 4 erori din 16 (ata, in, otel,
tara), față de 6 din 90 fără acest indicator. Eșantion mic, asociere
exploratorie. Celelalte șase erori sunt forme de nivel 2 clasificate 4,
toate în lotul de risc. Patru nu au sens eligibil în index (ghemuit,
utilizabil, împrejurare, învinețire). Industrializa are o singură gazdă,
iar tunet primește 4 chiar de la minimal.

Prioritate pentru un diagnostic offline al frecvenței pe grafii concurente
și al lipsei de sensuri la fallback. Măsurăm pe toate formele expuse,
separat pe loturi, erorile ≥2 evitate și introduse. Păstrăm pragurile
4/5 și scorurile actuale până la dovezi suplimentare.

## Reproducere

Din rădăcina proiectului, cu arhiva privată locală în variabila archive.
Scriptul verifică sursele, reconstruiește 2/5/5 pe cazurile eligibile și
compară cu simularea semantică salvată. În metrics.csv, fixed și added
sunt raportate la coloana vs, iar to5 și to4 înseamnă 4→5 și 5→4.

```sh
dir=docs/research/2026-12-22-final-audit
dest=$(mktemp -d)/results
python3 "$dir/audit.py" "$archive" "$dest"
diff -qr "$dir/results" "$dest"
```
