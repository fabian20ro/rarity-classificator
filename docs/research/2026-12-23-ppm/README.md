# Sensibilitatea regulii 4→3 la frecvența pe milion

**Păstrăm scorurile.** FineWeb la 1/milion este candidatul pentru
următorul audit offline. Rezultatul este identic pe controale cu cel
la 0,5, cu 2.061 de forme mai puțin expuse. CoRoLa la 0,5 obține
cel mai bun rezultat retrospectiv, exclusiv pentru cercetare
necomercială. Nicio variantă nu demonstrează siguranța pe nivelul 5.

[Metrici pe lot](results/metrics.csv) · [Schimbări simulate](results/changes.csv) ·
[Expunere](results/exposure.csv) · [Audit global](../2026-12-23-global-audit/README.md)

## Comparație

Aplicăm numai 4→3. Prag inclusiv în fiecare sursă cerută. FineWeb
necesită și ≥5 apariții, ≥3 documente și ≥2 gazde, CoRoLa ≥5 apariții.
O singură sursă înseamnă ignorarea completă a celeilalte, indiferent
dacă și aceasta trece pragul. Ambele înseamnă intersecție.
Păstrăm baza final_oof fără suprascrieri umane, cu wordfreq ajustat
în afara grupului pe pilot. Expunerea folosește snapshotul aplicat
din 22 decembrie, excluzând cele 200 protejate și cele 55 reținute.

| Sursă | Prag/milion | Schimbări 150 / 50 | Erori ≥2 pe 150 / 50 | Exacte 150 / 50 | Expuse |
|---|---:|---:|---:|---:|---:|
| Bază | — | 0 / 0 | 9 / 7 | 90 / 16 | 0 |
| FineWeb | 0,5 | 2 / 5 | 9 / 4 | 90 / 16 | 3.666 |
| FineWeb | 1 | 2 / 5 | 9 / 4 | 90 / 16 | 1.605 |
| FineWeb | 2 | 1 / 3 | 9 / 6 | 89 / 16 | 611 |
| CoRoLa | 0,5 | 4 / 10 | 9 / 3 | 90 / 20 | 4.374 |
| CoRoLa | 1 | 0 / 3 | 9 / 5 | 90 / 17 | 1.784 |
| CoRoLa | 2 | 0 / 1 | 9 / 6 | 90 / 16 | 672 |
| Ambele | 0,5 | 1 / 5 | 9 / 4 | 91 / 16 | 2.033 |
| Ambele | 1 | 0 / 3 | 9 / 5 | 90 / 17 | 615 |
| Ambele | 2 | 0 / 0 | 9 / 7 | 90 / 16 | 144 |

Toate reducerile provin din lotul de risc. Nicio eroare gravă nouă.
Cu final_frozen (baza ajustată pe tot pilotul), aceleași modificări și
aceleași câștiguri, pornind de la 8/150 și 7/50, cu 95 și 16 exacte.

- FineWeb la 1 aduce „ghemuit”, „utilizabil” și „împrejurare” în
  toleranță. Două acorduri exacte câștigate și două pierdute. CoRoLa
  la 0,5 recuperează în plus „tunet”. La pragul 2 FineWeb păstrează
  doar „ghemuit” dintre erorile grave, CoRoLa doar „împrejurare”.
- La 1/milion, intersecția reproduce CoRoLa pe controale cu 615 forme
  expuse în loc de 1.784. Cele 618 din auditul anterior includ trei
  rețineri. La 2/milion nicio evaluare nu acoperă intersecția.
- Doar 15 forme distincte din 200 sunt schimbate de cel puțin o
  variantă. Niciuna evaluată cu 5. Pentru 4→3, doar un 5 real poate
  deveni eroare nouă ≥2. Prin urmare, zero regresii nu testează
  principalul risc. Rezultatele pe 50 nu estimează efectul global.

## Următorul pas

Pe cele 1.605 expuse la FineWeb ≥1/milion verificăm offline ce
predicții independente de regula de frecvență sunt deja disponibile,
acoperirea și contradicțiile cu nivelul 5. Separăm lipsa dovezilor
de acord. Fără promovare pe baza acestui pilot.

## Reproducere offline

Din proiect, archive indică directorul privat build/d1. Reexecutăm
auditul global cu sursele verificate și cerem rezultate identice.
Verificăm monotonia selecției, intersecția și bilanțul erorilor.

```sh
set -e
h=docs/research/2026-12-23-ppm
dest=$(mktemp -d)
python3 "$h/run.py" "$archive" "$dest"
diff -qr "$h/results" "$dest"
```
