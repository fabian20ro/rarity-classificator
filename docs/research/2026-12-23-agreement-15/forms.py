"""Read only exact surface forms from the locally pinned dexonline archive."""

import csv
import sys
from pathlib import Path

from extract import rows

out = Path(sys.argv[2])
with (out / "pairs.csv").open() as f:
    keys = {r[k].encode() for r in csv.DictReader(f) for k in ("word", "partner")}
inf = {m[1]: [m[3][1:-1], m[5], m[6], m[7], m[8]] for m in rows("Inflection", 9)}
hits = {
    (m[3][1:-1], m[5], m[6]) for m in rows("InflectedForm", 10) if m[3][1:-1] in keys
}
wanted = {k for _, k, _ in hits}
lemmas = {
    m[1]: (m[3][1:-1], m[15][1:-1], m[17][1:-1])
    for m in rows("Lexeme", 23)
    if m[1] in wanted
}
with (out / "dex.csv").open("w", newline="") as f:
    writer = csv.writer(f, lineterminator="\n")
    writer.writerow(
        "surface lexeme lemma model restriction inflection type gender number case article".split()
    )
    for w, k, i in sorted(hits):
        writer.writerow([v.decode() for v in (w, k, *lemmas[k], i, *inf[i])])
