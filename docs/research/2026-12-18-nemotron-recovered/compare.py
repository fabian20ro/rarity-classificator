"""Offline lower-median replay on the 14 frozen pairs."""

import csv
import json
from pathlib import Path
import runpy

from classificator.evaluation.dataset import _sha256

here = Path(__file__).resolve().parent
pilot = here.parent / "2026-12-18-nemotron"
stats = runpy.run_path(str(pilot / "replay.py"))["stats"]
control = pilot / "results/predictions.csv"
source = here / "probabilities.csv"
if (
    _sha256(control) != "8d49d37f31c86cbd3eb9cd33efd4a8bdb88d29087251d0d06bd5ae6f511dc07d"
    or _sha256(source) != "10711258b10a9165c8371e0ed1c831109ff9e868767ed897cf473f5abb1c911b"
):
    raise ValueError("Changed inputs")

with control.open() as stream:
    original = {r["word_id"]: r for r in csv.DictReader(stream)}
rows = []
with source.open() as stream:
    for r in csv.DictReader(stream):
        old = original[r["word_id"]]
        if old["word"] != r["word"] or old["defined"] != "0":
            raise ValueError("Invalid pairing")
        p = [float(r[f"p_L{i}"]) for i in range(1, 6)]
        score = 1 + sum(sum(p[k:]) > 0.5 for k in range(1, 5))
        rows.append(
            dict(
                word=r["word"],
                cohort=old["cohort"],
                human_level=int(old["human_level"]),
                original=int(old["nemotron"]),
                enriched=score,
                missing_pos=r["missing_pos"],
            )
        )
if len({r["word"] for r in rows}) != len(rows) or len(rows) != 14:
    raise ValueError("Wrong cohort")
report = {}
for group in ("150", "50", "all", "complete", "partial"):
    subset = [
        r
        for r in rows
        if group in ("all", r["cohort"], "partial" if r["missing_pos"] else "complete")
    ]
    report[group] = {m: stats(subset, m, "original") for m in ("original", "enriched")}
print(json.dumps(dict(metrics=report, pairs=rows), ensure_ascii=False, indent=2))
