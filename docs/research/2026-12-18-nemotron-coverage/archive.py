"""Reconcile private native records against all frozen control and pair projections."""

import csv
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory

from classificator.evaluation.dataset import _sha256

HERE = Path(__file__).resolve().parent
DOC = HERE.parent
study = runpy.run_path(str(DOC / "2026-12-18-nemotron-signals/compare.py"))
pilot = study["pilot"]
experiment = runpy.run_path(str(DOC / "2026-12-18-nemotron-diacritics/compare.py"))
recovered = runpy.run_path(str(DOC / "2026-12-18-nemotron-recovered/project.py"))


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def records(root):
    original = root / "nemotron-2026-12-18"
    variants = root / "nemotron-2026-12-18-diacritics"
    extra = root / "nemotron-pairs-2026-12-18"
    paths = {p: len(list(p.glob("*.json"))) for p in root.glob("nemotron-*/records")}
    if paths != {original / "records": 200, variants / "records": 478, extra / "records": 14}:
        raise ValueError("Recheck available Nemotron archives")
    with TemporaryDirectory() as tmp:
        temp = Path(tmp)
        pilot["project"](root, original / "records", temp / "original.csv")
        experiment["project"](original, variants / "records", temp / "variants.csv")
        recovered["project"](extra, temp / "probabilities.csv")
        for path, digest in [
            ("original.csv", "835a818a94205dc23c003dca60fd8354d2fd01281ce58fcdda1336cb07d110ab"),
            ("variants.csv", "42a586219e76e3ed3cebdfce991afdd558f2258cbe9383dba71d271cebb5010a"),
            (
                "probabilities.csv",
                "10711258b10a9165c8371e0ed1c831109ff9e868767ed897cf473f5abb1c911b",
            ),
        ]:
            if _sha256(temp / path) != digest:
                raise ValueError(f"Changed projection {path}")
        base = read(temp / "variants.csv")
        enriched = {r["word_id"]: r for r in read(temp / "probabilities.csv")}
    pairs = study["drops"]["frozen"](
        DOC / "2026-12-18-nemotron-signals/results/pairs.csv",
        "a15ba495eee323d869199748c649252c0641f7f071e5515c859bcfcebe8424c3",
    )
    saved = {r["word_id"]: r for r in pairs}

    def score(row, prefix):
        p = [float(row[prefix + k]) for k in pilot["P"]]
        return 1 + sum(sum(p[i:]) > 0.5 for i in range(1, 5))

    result = {}
    for row in base:
        wid = row["word_id"]
        w = row["word"]
        without = score(row, "pos_")
        defined = json.loads((original / "records" / f"{wid}.json").read_text())["request"][
            "state"
        ]["evidence"]["senses"]
        after = (
            score(row, "original_")
            if defined
            else score(enriched[wid], "")
            if wid in enriched
            else None
        )
        if after is not None:
            r = saved[wid]
            if (r["word"], int(r["without"]), int(r["with_senses"])) != (w, without, after):
                raise ValueError("Inconsistent pair")
        result[w] = (wid, without, after)
    if len(result) != 200 or sum(a is not None for _, _, a in result.values()) != 153:
        raise ValueError("Invalid archive")
    return result
