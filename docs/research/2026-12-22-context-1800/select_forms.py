"""Reproduce the two exploratory signals using only archived inputs."""

import csv
import runpy
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from classificator.evaluation.dataset import _sha256, _write_csv

if not __debug__:
    raise RuntimeError("Assertions required")
root, out = map(Path, sys.argv[1:])
prior = Path(__file__).resolve().parents[1] / "2026-12-22-spelling-fallback"
with TemporaryDirectory() as tmp:
    sys.argv = [str(prior / "audit.py"), str(root), str(Path(tmp) / "replay")]
    d = runpy.run_path(sys.argv[0])
    for p in (prior / "results").iterdir():
        assert p.read_bytes() == (Path(tmp) / "replay" / p.name).read_bytes()
targets = {}
for w, (value, i, j, action) in d["forms"].items():
    if w in d["refs"]:
        continue
    h = int(d["fw"][w][0])
    count, n = map(int, d["co"][w])
    rivals = []
    if value and int(i) + int(j):
        rivals = [k for k in d["variants"](w) if d["freq"].get(k, 0) > float(value)]
        if not rivals:
            continue
    elif value or int(i) + int(j) or w in d["strict"] or h < 5 or count * 1_000_000 < n:
        continue
    levels = d["levels"][w]
    assert len(set(levels)) == 1 and (levels[0] < 4 if rivals else levels[0] == 4)
    targets[w] = dict(
        word=w,
        route="spelling" if rivals else "fallback",
        ids=len(levels),
        level=levels[0],
        rivals="|".join(rivals),
        hosts=h,
        corola=count,
    )
assert Counter(r["route"] for r in targets.values()) == {
    "spelling": 325,
    "fallback": 1475,
}
assert sum(r["ids"] for r in targets.values()) == 1845
_write_csv(
    out / "targets.csv", list(next(iter(targets.values()))), list(targets.values())
)
docs = {}
for folder in ("fineweb-2026-10-26", "fineweb-50-2026-12-18", "fineweb-412-2026-12-22"):
    path = root / folder / "source/concordances.csv"
    print(folder, _sha256(path))
    with path.open(newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["word"] in targets]
    print(len(rows), len({r["word"] for r in rows}))
    for r in rows:
        key = r["word"], r["sha256"]
        host = urlsplit(r["url"]).hostname.removeprefix("www.")
        docs.setdefault(
            key, dict(word=key[0], document=key[1], host=host, context=r["context"])
        )
_write_csv(out / "docs.csv", list(next(iter(docs.values()))), list(docs.values()))
