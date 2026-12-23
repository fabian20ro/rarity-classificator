"""Cross-check form summaries against individual provenance paths."""

import csv
import hashlib
import sys
from pathlib import Path

work, results = map(Path, sys.argv[1:])


def read(file):
    with file.open(newline="") as stream:
        return list(csv.DictReader(stream))


paths = read(results / "paths.csv")
rows = read(results / "forms.csv")
if not __debug__:
    raise RuntimeError("Assertions required")
for p, r in zip(paths, read(work / "definitions.csv"), strict=True):
    assert all(r[k] == v for k, v in p.items())
    assert hashlib.sha256(r["text"].encode()).hexdigest() == p["sha256"]
    if p["status"] in ("candidate", "literal") or p["documents"]:
        assert p["source_ids"] and p["sources"] and r["text"]
forms = {r["word"]: r for r in rows}
assert len(rows) == len(forms) == 761
for w, r in forms.items():
    docs = set(r["documents"].split("|"))
    assert len(docs) == 2
    chosen = [
        p for p in paths if p["word"] == w and p["status"] in ("candidate", "literal")
    ]
    assert len({p["sense"] for p in chosen}) == int(r["candidates"])
    common = {p["sense"] for p in chosen if set(p["documents"].split("|")) == docs}
    assert common == set(filter(None, r["common_ids"].split("|"))) and len(
        common
    ) == int(r["shared"])
    phrases = {
        p["sense"]
        for p in paths
        if p["word"] == w
        and p["status"] == "phrase"
        and set(p["documents"].split("|")) == docs
    }
    assert phrases == set(filter(None, r["phrase_ids"].split("|")))
assert forms["acetic"]["phrase_ids"] == "6731" and not forms["acetic"]["common_ids"]
assert (
    forms["locațiune"]["phrase_ids"] == "300514"
    and "300514" not in forms["locațiune"]["common_ids"]
)
assert forms["nație"]["common_ids"] == "262018"
assert forms["remis"]["models"] == "PT" and forms["remis"]["candidates"] == "0"
assert not forms["remis"]["phrase_ids"]
assert sum(bool(r["common_ids"]) for r in rows) == 729
assert sum(bool(r["common_ids"] or r["phrase_ids"]) for r in rows) == 732
print("Verified", len(paths), "paths and", len(rows), "forms")
