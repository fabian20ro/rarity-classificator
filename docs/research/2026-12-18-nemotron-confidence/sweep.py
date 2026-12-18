"""Offline abstention on already confirmed pairs."""

from decimal import Decimal
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.d1_publication import _rename_exclusive

HERE = Path(__file__).resolve().parent
PILOT = HERE.parent / "2026-12-18-nemotron-sense-100"
pilot = runpy.run_path(str(PILOT / "compare.py"))
read, write = pilot["read"], pilot["write"]
GRIDS = {"probability": (50, 60, 70, 80, 90, 95, 99), "margin": (10, 20, 30, 40, 50)}


def confidence(documents):
    scores = []
    margins = []
    for doc in documents:
        alternatives = json.loads(doc["probabilities"], parse_float=Decimal, parse_int=Decimal)
        winner = alternatives.pop(doc["choice"])
        scores.append(winner)
        margins.append(winner - max(alternatives.values()))
    return dict(probability=min(scores), margin=min(margins))


def summarize(rows, positives, metric="probability", cutoff=Decimal(0)):
    kept = [r for r in rows if r[metric] >= cutoff]
    correct = sum(r["reference"] == "same" for r in kept)
    lost = sum(r["reference"] == "same" for r in rows) - correct
    return dict(
        metric=metric,
        cutoff=cutoff,
        confirmed=len(kept),
        correct=correct,
        false=len(kept) - correct,
        exact_both=sum(int(r["exact_both"]) for r in kept),
        false_removed=len(rows) - len(kept) - lost,
        correct_lost=lost,
        precision=f"{correct / len(kept):.4f}" if kept else "",
        recall=f"{correct / positives:.4f}",
    )


def replay(out):
    source = PILOT / "predictions.csv"
    with TemporaryDirectory(dir=out.parent) as tmp:
        verified = Path(tmp) / "verified"
        snapshot = Path(tmp) / "predictions.csv"
        snapshot.write_bytes(source.read_bytes())
        pilot["compare"](snapshot, verified)
        docs = {(r["word"], r["slot"]): r for r in read(snapshot)}
        pairs = read(verified / "pairs.csv")
        rows = []
        for pair in pairs:
            if pair["predicted"] == "same":
                both = [docs[pair["word"], slot] for slot in ("1", "2")]
                rows.append(dict(**pair, choice=both[0]["choice"], **confidence(both)))
        positives = sum(p["reference"] == "same" for p in pairs)
        results = [summarize(rows, positives)]
        for metric, thresholds in GRIDS.items():
            results.extend(summarize(rows, positives, metric, Decimal(t) / 100) for t in thresholds)
        stage = Path(tmp) / "results"
        stage.mkdir()
        write(stage / "ledger.csv", rows)
        write(stage / "thresholds.csv", results)
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
