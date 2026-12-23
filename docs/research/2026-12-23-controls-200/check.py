"""Regression checks for the two fixed cohorts and the no-score evidence boundary."""

import csv
import sys
from pathlib import Path

if not __debug__:
    raise RuntimeError("Assertions required")
folder = Path(sys.argv[1])


def read(name):
    with (folder / name).open(newline="") as f:
        return list(csv.DictReader(f))


rows = read("controls.csv")
assert len(rows) == len({r["word"] for r in rows}) == 200
assert sum(int(r["docs"]) for r in rows) == 321
assert sum(r["phrase"] == "1" for r in rows) == 1
assert not {"truth", "base", "frozen", "cohort"} & read("forms.csv")[0].keys()
for cohort, counts in [("150", (11, 27, 9, 9, 9)), ("50", (9, 7, 7, 5, 7))]:
    batch = [r for r in rows if r["cohort"] == cohort]
    assert len(batch) == int(cohort)
    assert (
        tuple(sum(r["group"] == g for r in batch) for g in ["unique", "multiple"])
        == counts[:2]
    )
    for g, total in zip(["none", "unique", "multiple"], counts[2:], strict=True):
        errors = 0
        for r in batch:
            b = int(r["base"])
            if g != "none" and r["group"] == g and b == 4 and r["absent"] == "True":
                b = 3
            errors += abs(b - int(r["truth"])) >= 2
        assert errors == total
changes = [
    r for r in read("changes.csv") if r["baseline"] == "base" and r["rule"] == "union"
]
assert {r["word"] for r in changes if r["truth"] == "5"} == {"descojit"}
assert {r["word"] for r in changes if r["truth"] == "2"} == {
    "împrejurare",
    "utilizabil",
    "învinețire",
}
assert not any(r["rule"] == "phrase" for r in read("changes.csv"))
print("200 controls and paired changes verified")
