"""Freeze protected forms and original snippets without any scores or audit decisions."""

import csv
import sys
from pathlib import Path
from urllib.parse import urlsplit

from classificator.evaluation.dataset import _write_csv

root, work = map(Path, sys.argv[1:])


def read(name):
    with (root / name).open(newline="") as f:
        yield from csv.DictReader(f)


words = {
    r["word"]
    for r in read("nemotron-coverage-2026-12-18/results/inventory.csv")
    if r["action"] == "protected"
}
rows = [
    dict(word=r["word"], loc=r["loc"], detail=r["loc_detail"])
    for r in read("nemotron-coverage-2026-12-18/index/forms.csv")
    if r["word"] in words
]
assert len(words) == len(rows) == 200
_write_csv(work / "controls.csv", list(rows[0]), rows)
docs = [
    dict(
        word=r["word"],
        document=r["sha256"],
        host=urlsplit(r["url"]).hostname.removeprefix("www."),
        context=r["context"],
    )
    for r in read("fineweb-2026-10-26/source/concordances.csv")
    if r["word"] in words
]
_write_csv(work / "docs.csv", list(docs[0]), docs)
