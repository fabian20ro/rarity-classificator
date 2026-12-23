"""Bind local language and POS annotations at a common offset."""

import csv
import sys
from pathlib import Path

from classificator.evaluation.dataset import _lexeme, _write_csv

work = Path(sys.argv[1])


def read(name):
    with (work / name).open(newline="") as f:
        yield from csv.DictReader(f)


docs = {(r["word"], r["document"]): r for r in read("docs.csv")}
rows = []
for o, l in zip(read("pos.csv"), read("language.csv"), strict=True):
    w = o["word"]
    assert all(o[k] == l[k] for k in ("word", "document", "offset"))
    d = docs[w, o["document"]]
    direct = (
        l["local"] == l["whole"] == "ro"
        and not l["quality"]
        and _lexeme(o["lemma"]) == w
        and "VerbForm=Part" not in o["morph"]
    )
    rows.append(dict(o, direct=direct, host=d["host"]))
assert len(rows) == 335 and len(docs) == 321
_write_csv(work / "occurrences.csv", list(rows[0]), rows)
