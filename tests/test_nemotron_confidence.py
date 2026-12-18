from decimal import Decimal
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1] / "docs/research/2026-12-18-nemotron-confidence"
sweep = runpy.run_path(str(ROOT / "sweep.py"))


def test_weaker_document_and_strongest_alternative_including_abstention():
    docs = [
        dict(choice="S1", probabilities='{"S1":0.65,"none_supported":0.20,"unclear":0.15}'),
        dict(choice="S1", probabilities='{"S1":0.70,"none_supported":0.01,"unclear":0.29}'),
    ]
    scores = sweep["confidence"](docs)
    assert scores == dict(probability=Decimal("0.65"), margin=Decimal("0.41"))
    rows = [dict(reference="same", exact_both="0", **scores)]
    assert sweep["summarize"](rows, 2, "margin", Decimal(".41"))["correct"] == 1
    empty = sweep["summarize"](rows, 2, "probability", Decimal(".66"))
    assert empty["precision"] == "" and empty["correct_lost"] == 1


def test_replay_frozen_pairs(tmp_path):
    out = tmp_path / "output"
    sweep["replay"](out)
    for name in ("ledger.csv", "thresholds.csv"):
        assert (out / name).read_bytes() == (ROOT / "results" / name).read_bytes()
    rows = sweep["read"](out / "thresholds.csv")
    assert len(rows) == 13
    for row in rows:
        assert int(row["correct"]) + int(row["correct_lost"]) == 14
        assert int(row["false"]) + int(row["false_removed"]) == 9
