"""Offline diagnostic on archived context decisions, with no external data dependencies."""

import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.d1_residual import audit_residual
from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.dataset import _sha256

ROOT = Path(__file__).resolve().parent.parent
SCORES = ROOT / "2026-12-15-d1-gap/results/dec.csv"
POS = ROOT / "2026-11-09-spacy-pos/comparison.csv"


def check_inputs():
    if (
        _sha256(SCORES) != "ba9e72e3a4c0c9b8315cbca1ef40f19745f0696c13489fc01fd44573a754e2c5"
        or _sha256(POS) != "6a6dae9c9f1e281ae5431507e615f54b6ebb221a9c98bc7264cbf273552c34be"
    ):
        raise ValueError("Frozen audit inputs changed")


def replay(output):
    check_inputs()
    rows, report = audit_residual(SCORES, POS)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "results"
        stage.mkdir()
        with (stage / "audit.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        (stage / "report.json").write_text(json.dumps(report, indent=2) + "\n")
        check_inputs()
        _rename_exclusive(stage, output)


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
