"""Audit the local inventory. Keep per-form results private."""

import csv
import json
import sys
from collections import Counter
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from wordfreq import get_frequency_dict
from classificator.evaluation.ambiguity import spelling_counts
from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.dataset import _sha256, _read_csv, _write_csv
from classificator.evaluation.inventory_screen import screen_csv
from classificator.evaluation.local_evidence import _loc
from lexical import SAMPLE

HERE = Path(__file__).resolve().parent


def run(root, work, out):
    inventory = root / "conservative-export-2026-11-01/export/candidate.csv"
    fineweb = root / "fineweb-2026-10-26/source/frequencies.csv"
    loc = root / "independent-evidence-2026-10-30/inputs/loc.txt"
    pos = work / "pos.csv"
    lex = work / "lex.json"
    scores = sorted(root.glob("omni-*/**/probabilities.csv"))
    sources = [inventory, fineweb, loc, pos, lex, SAMPLE, *scores]

    def hashes():
        return {str(p.relative_to(root)) if p in scores else p.name: _sha256(p) for p in sources}

    frozen = hashes()
    if frozen != json.loads((HERE / "sources.json").read_text()) or version("wordfreq") != "3.1.1":
        raise ValueError("Unexpected inputs")
    sample = {r["word"] for r in _read_csv(SAMPLE, {"word"})}
    cached = set()
    for path in scores:
        with path.open(newline="") as stream:
            cached.update(r["word"] for r in csv.DictReader(stream) if r["primitive"] == "score")
    # Other variants are not substitutes. Stop if any overlap needs protocol review.
    saved = _read_csv(inventory, {"word", "decision_source"})
    if cached - {r["word"] for r in saved if r["decision_source"] == "human"} - sample:
        raise ValueError("Review Score provenance before reuse")
    alternatives = spelling_counts(
        inventory, (r["word"] for r in saved), get_frequency_dict("ro", "best")
    )
    data = json.loads(lex.read_text())
    rows = screen_csv(
        inventory,
        fineweb,
        pos,
        sample,
        _loc(loc),
        alternatives,
        cached,
        sense_pos={w: set(d["labels"]) for w, d in data.items()},
    )
    if {r["word"] for r in rows} != data.keys() or len(rows) != 28145:
        raise ValueError("Wrong scope")
    for r in rows:
        r["dex"] = data[r["word"]]["status"]
    need = [r for r in rows if r["action"] == "need_score"]
    observed = [r for r in rows if r["baseline"] != 4]
    report = dict(
        upload_allowed=False,
        forms=len(rows),
        observed=len(observed),
        fallback=len(rows) - len(observed),
        actions=Counter(r["action"] for r in rows),
        with_alternative=sum(r["action"] != "no_alternative" for r in observed),
        score_archives=len(scores),
        score_forms=len(cached),
        overlap=len(cached & data.keys()),
        score_requests=len(need),
        dex=Counter(r["dex"] for r in rows),
        score_dex=Counter(r["dex"] for r in need),
        score_inventory_rows=sum(len(r["word_ids"].split("|")) for r in need),
        score_pos=Counter(r["observations"].split("|")[0] for r in need),
    )
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "screen"
        stage.mkdir()
        for name, group in [("screen", rows), ("need-score", need)]:
            path = stage / f"{name}.csv"
            _write_csv(path, list(rows[0]), group)
            report[name + "_sha256"] = _sha256(path)
        (stage / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        if frozen != hashes():
            raise ValueError("Inputs changed")
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
