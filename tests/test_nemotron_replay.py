"""Regression checks against frozen offline data. No model or private files."""

import csv
from pathlib import Path
import runpy

import pytest

ROOT = Path(__file__).resolve().parents[1] / "docs/research/2026-12-18-nemotron"
replay = runpy.run_path(str(ROOT / "replay.py"))


def test_identical_distributions_reproduce_all_d1_decisions(tmp_path):
    original, _ = replay["controls"]()
    scores = tmp_path / "control.csv"
    replay["write"](
        scores,
        [
            dict(word_id=wid, word=row["word"], defined=0, **{k: row[k] for k in replay["P"]})
            for wid, row in original.items()
        ],
    )
    replay["replay"](scores, tmp_path / "out")
    with (tmp_path / "out/predictions.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 200
    for suffix in ("", "_fit", "_rule"):
        assert all(r["d1" + suffix] == r["nemotron" + suffix] for r in rows)


def test_wrong_spelling_aborts_publication(tmp_path):
    scores = tmp_path / "wrong.csv"
    text = (ROOT / "probabilities.csv").read_text()
    scores.write_text(text.replace(",ata,", ",ața,", 1))
    with pytest.raises(ValueError, match="prediction grid"):
        replay["replay"](scores, tmp_path / "out")
    assert not (tmp_path / "out").exists()
