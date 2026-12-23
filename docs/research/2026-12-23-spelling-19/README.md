# Grafii concurente și frecvențe divergente

**Păstrăm scorurile.** În [auditul global](../2026-12-23-global-audit/README.md),
19 forme automate cu grafii concurente au o frecvență wordfreq de cel
puțin zece ori mai mare decât în CoRoLa. Toate au minimum cinci apariții
în CoRoLa. 11 sunt la nivelul 2, opt la 3. Pentru 18 există și un
concurent mai frecvent în wordfreq. Semnalul poate fi cauzat de pierderea
diacriticelor sau de diferențe între corpusuri.

Simulăm +1 și +2, plafon la 4. Folosim aceeași selecție pe evaluările
existente înainte de suprascrierile umane. Cele 19 forme nu au etichete.
Raportăm erori ≥2 pe 150 / 50. Baza este 9 / 7.

| Raport minim | Expuse | Cu rival mai frecvent | +1 | +2 |
|---|---:|---:|---:|---:|
| 5× | 58 | 39 | 8 / 7 | 8 / 6 |
| 10× | 19 | 18 | 8 / 7 | 7 / 6 |
| 20× | 8 | 8 | 9 / 7 | 8 / 7 |

- La 10× sunt doar trei controale, toate deja cunoscute ca erori.
  +1 rezolvă „in”. +2 aduce și „tara” și „otel” în toleranță.
  La 5×, +2 mută „as” de la 1 la 3, o regresie gravă.
  La 20× doar „tara” mai trece pragul dintre controale.
- Condiția suplimentară de frecvență a rivalului lasă aceleași
  controale la fiecare prag. Cu baza ajustată pe întregul pilot
  rezultă aceleași câștiguri și pierderi, pornind de la 8 / 7.
- Dintre cele 19, numai cele 11 de nivel 2 ar primi efectiv +2.
  Un 2 corect ar deveni eroare gravă. Niciun control de la 10× nu
  testează acest risc. Sunt necesare dovezi independente înaintea aplicării.

[Metrici](results/summary.csv) · [Schimbări pe controale](results/changes.csv)

CoRoLa exclusiv pentru cercetare necomercială. Lista cu frecvențe și
concurenți rămâne locală. Scriptul reproduce auditurile anterioare,
verifică amprentele fișierelor și confirmă în snapshot nivelul 5 pentru
„bromocet”, „cașerare” și „eolit”. „Caserare” nu apare separat.

Din proiect, archive indică directorul privat build/d1.

```sh
set -e
p=docs/research/2026-12-23-spelling-19
dest=$(mktemp -d)
PYTHONPATH=src "$archive/exact-form-code/.venv/bin/python" "$p/run.py" "$archive" "$dest/results" "$dest/private"
diff -qr "$p/results" "$dest/results"
```
