"""Replay both archived snapshots into a new output directory."""

import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.d1_documents import compare_gap
from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.dataset import _sha256

ROOT = Path(__file__).resolve().parent.parent
SCORES = ROOT / "2026-12-14-d1-selective"
CONTROLS = ROOT / "2026-12-14-d1-documents/results"
HASHES = {
    "dec": "8393f8a2571b23d4c69ee025beb11c11d1de5c7834e99ac35e0496b5263c38aa",
    "nov": "5af673b3104e953fadf1fb371e6fcd2798bc603af82f58a79fe94b53409daaa9",
}
CONTROL_HASH = "39e42abc55b4dff2afdac3b28942f2b41c25a3262b2be7d38ed43def34e3ff9b"


def check_inputs():
    for date, digest in HASHES.items():
        if (
            _sha256(SCORES / f"{date}-predictions.csv") != digest
            or _sha256(CONTROLS / f"{date}.csv") != CONTROL_HASH
        ):
            raise ValueError(f"Changed {date} input")


def replay(output):
    check_inputs()
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "results"
        stage.mkdir()
        for date in HASHES:
            rows, report = compare_gap(SCORES / f"{date}-predictions.csv", CONTROLS / f"{date}.csv")
            with (stage / f"{date}.csv").open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
            (stage / f"{date}.json").write_text(
                json.dumps(report, indent=2, allow_nan=False) + "\n"
            )
        check_inputs()
        _rename_exclusive(stage, output)


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
