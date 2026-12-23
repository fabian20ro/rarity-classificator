"""Read participles for the pinned controls or inventory from the private archive."""

import csv
import sys
from pathlib import Path

from extract import controls, pool, rows, words, work

from classificator.evaluation.dataset import _sha256

if sys.argv[2:3] == ["--inventory"] and len(sys.argv) == 4:
    if (
        _sha256(pool)
        != "bfeca15bda1be53dfa2be334c8741218c628416063559d6bd258d7104acd9ef4"
    ):
        raise ValueError(pool)
    with pool.open() as f:
        words = {r["word"] for r in csv.DictReader(f)}
    work = Path(sys.argv[3])
elif not controls:
    raise ValueError("use --controls or --inventory OUTPUT_DIR")


keys = {w.encode() for w in words}
ids = [
    (m[3][1:-1].decode(), m[5].decode(), m[6].decode())
    for m in rows("InflectedForm", 10)
    if m[6] in (b"52", b"106") and m[3][1:-1] in keys
]
wanted = {k.encode() for _, k, _ in ids}
lemmas = {
    m[1].decode(): m[3][1:-1].decode()
    for m in rows("Lexeme", 23)
    if m[1] in wanted and m[15] in (b"'VT'", b"'V'")
}
with (work / "participles.csv").open("w", newline="") as f:
    writer = csv.writer(f, lineterminator="\n")
    writer.writerow(["word", "lexeme", "inflection", "verb"])
    for w, k, i in sorted(set(ids)):
        writer.writerow([w, k, i, lemmas[k]])
