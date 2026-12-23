# Audit global offline · 23 decembrie 2026

**Păstrăm scorurile. Prioritatea este separarea nivelului 4 implicit de
formele uzuale.** Am verificat copia de după aplicare din 22 decembrie,
16:36 UTC, SHA-256 ca3e9d89…b47d89a. Identitatea, POS-ul, frecvențele
și nivelurile coincid între surse la legarea prin ID-urile de producție
și de cercetare. Cele 55 de forme reținute au rămas la nivelul anterior.
Nicio verificare live. O grafie exactă are același scor pe toate POS-urile.

| [Distribuție](results/distribution.csv) | 1 | 2 | 3 | 4 | 5 | Total |
|---|---:|---:|---:|---:|---:|---:|
| ID-uri | 978 | 7.981 | 4.996 | 62.113 | 1.630 | 77.698 |
| Forme | 876 | 7.507 | 4.745 | 60.442 | 1.577 | 75.147 |
| Procent forme | 1,17 | 9,99 | 6,31 | 80,43 | 2,10 | 100 |
| Protejate | 51 | 46 | 45 | 30 | 28 | 200 |
| Automate cu wordfreq | 825 | 5.867 | 4.123 | 0 | 0 | 10.815 |
| Automate fără wordfreq | 0 | 1.594 | 577 | 60.412 | 1.549 | 64.132 |

Dintre cele 64.132 fără frecvență, politica a schimbat 3.720 față de
valoarea implicită 4. Toate cele 60.412 rămase la 4 provin din fallback,
54.586 fără scor minimal în lotul de propuneri. Concentrarea descrie
acoperirea surselor. Nu avem o distribuție țintă justificată.

## [Erori de minimum două niveluri](results/errors.csv)

Cele 200 protejate coincid integral cu referința prin construcție.
Reproducem [simularea fără suprascriere umană](../2026-12-22-final-audit/README.md).
Pe 150 folosim wordfreq ajustat în afara grupului testat, pe 50 baza
arhivată anterior. Pragurile și prompturile au fost explorate pe aceste
date. Lotul de 50 a fost selectat pentru dezacord, inclusiv cu GPT.
Nu extrapolăm rata de eroare la inventar.

| Metodă | 150 | 50 |
|---|---:|---:|
| Wordfreq + fallback | 11 | 13 |
| Politica 2/5/5 cu protecții | 9 | 7 |
| Politica cu baza ajustată pe întregul pilot | 8 | 7 |
| Nemotron minimal | 13 | 9 |
| GPT | 3 | 19 |
| D1 Score | 41 | 7 |

Politica evită 2 și 6 erori fără regresii grave față de bază. Acord
exact 90/150 și 16/50. Din cele 16 erori, zece sunt pe ruta wordfreq
și șase pe fallback. [Lista erorilor](../2026-12-22-final-audit/results/remaining.csv).

| Nivel real | 150 | 50 |
|---|---:|---:|
| 1 | 3/51 | fără exemple |
| 2 | 0/31 | 6/15 |
| 3 | 1/25 | 0/20 |
| 4 | 2/21 | 0/9 |
| 5 | 3/22 | 1/6 |

Doar 9/28 de nivel 5 sunt exacte. Alte 15 sunt estimate la 4, în
toleranță. Invers, 3/30 de nivel 4 sunt estimate la 5. Cele patru
erori grave la nivelul 5 sunt ata, carter, dorian și otel, toate cu
frecvență. Ajustarea graniței 4/5 nu le rezolvă.

## [Dezacorduri de scor](results/disagreements.csv)

- Fără cele 200 protejate. Nemotron minimal diferă cu ≥2 de baza 4
  la 3.034/9.546 de propuneri și de scorul aplicat la
  [1.428/9.546](results/model_gaps.csv), toate spre niveluri mai mici.
  1.259 n-au îndeplinit condițiile, 113 au risc de grafie/POS, 55 au
  fost reținute explicit și una a fost limitată la 3. La 53 diferența
  este ≥3. Dictionary diferă de minimal numai între 4 și 5 pe 1.736
  din 4.095 comune. Aceasta este o selecție condiționată.
- Pe cele 950 fără evaluări umane, GPT diferă grav de scorul actual
  la 108, D1 la 54. GPT și D1 diferă între ele la 171.
  [Nouă cazuri comune](results/shared950.csv) au ambele predicții cu
  ≥2 sub nivelul actual, inclusiv „revizui” și „rectifica”.
  Qwen acoperă 19/950 și 12/50. Niciun vot nu este etichetă umană.
- [Frecvențe](results/ratios.csv) pe forme automate cu date suficiente.
  Luăm raportul frecvențelor relative, fără a converti ordinele de
  mărime în niveluri. Diferențe ≥10× la 90/10.799 wordfreq–FineWeb,
  227/10.814 wordfreq–CoRoLa și 1.122/22.343 FineWeb–CoRoLa.
  FineWeb cere ≥5 apariții, ≥3 documente și ≥2 gazde, CoRoLa ≥5
  apariții. Lipsurile nu sunt frecvențe zero în comparații.

## [Priorități și simulări](results/signals.csv)

1. **Fallback 4→3.** Cu [suport în ambele corpusuri](results/support.csv),
   9.819 de forme expuse. Pe 150, zero erori grave evitate sau noi
   și un acord exact pierdut net. Pe 50, cinci evitate și una nouă
   („pustnici”). Dacă cerem și ≥1 apariție la milion în fiecare corpus,
   rămân 618 forme, dintre care 37 cu minimal și trei reținute explicit.
   Niciun exemplu pe 150. Pe 50, „ghemuit” și „împrejurare” intră
   în toleranță, „muls” devine exact. Doar trei observații. CoRoLa
   singură ar evita o eroare și introduce șase pe cele două loturi.
2. **Grafii concurente.** Pentru 690 de forme cu alternative, +1
   ar evita două erori și introduce două. Cu wordfreq ≥10× CoRoLa
   rămân 19 forme expuse. Pe controale se corectează eroarea la „in”,
   „tara” și „otel” rămân la distanță doi. Verificăm separat riscul de
   pierdere a diacriticelor. Nu transferăm automat frecvența.
3. **Restul dezacordurilor.** Verificăm întâi suprapunerea cu cele nouă
   cazuri comune GPT/D1. Amânăm schimbarea pragului 4/5 și regulile
   sintactice. Nu justifică reclasificare globală.

Pragurile de 1/milion și 10× sunt diagnostice exploratorii. Urmează
sensibilitate la praguri și excluderea fiecărei surse pe rând. Păstrăm
cele 55 de rețineri și protecția umană. CoRoLa rămâne pentru cercetare
necomercială. Listele derivate rămân locale.

## Reproducere offline

archive indică build/d1 privat. Ultimul argument este opțional și
produce cele două liste private. Folosiți directoare noi.

```sh
set -e
dest=$(mktemp -d)
f=docs/research/2026-12-22-final-audit
g=docs/research/2026-12-23-global-audit
python3 "$f/audit.py" "$archive" "$dest/controls"
diff -qr "$f/results" "$dest/controls"
python3 "$g/run.py" "$archive" "$dest/global" "$dest/private"
diff -qr "$g/results" "$dest/global"
```
