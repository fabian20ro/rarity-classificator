"""Offline CSV replay on the independent 1000. No new fits or labels."""

import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.d1_coverage import coverage
from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.dataset import _sha256
from classificator.evaluation.judge_comparison import _indexed

ROOT = Path(__file__).resolve().parent
FEATURES = ROOT / "features.csv"
CONTROL = ROOT.parent / "2026-12-14-d1-documents/results/nov.csv"
FITS = ROOT.parent / "2026-11-08-d1-score-v3/fits.json"


def check_inputs():
    for path, digest in [
        (FEATURES, "8af92d159f7595e59cfe2bcadf4062591d065fe5eea1b5c5eb2bd833bcc1e08c"),
        (CONTROL, "39e42abc55b4dff2afdac3b28942f2b41c25a3262b2be7d38ed43def34e3ff9b"),
        (FITS, "d62809c975e31884f32c09b1ab23968e04315bcaa79b18f42da2f511edc9035e"),
    ]:
        if _sha256(path) != digest:
            raise ValueError(f"Changed input {path.name}")


def replay(output):
    check_inputs()
    control = _indexed(CONTROL, {"word", "cohort"})
    reviewed = {k: r["word"] for k, r in control.items() if r["cohort"] == "50"}
    fit = json.loads(FITS.read_text())["full150"]
    rows, report = coverage(FEATURES, reviewed, fit)
    if len(reviewed) != 50 or len(rows) != 1000 or len({r["word"] for r in rows}) != 1000:
        raise ValueError("Invalid cohort size")
    for r in rows:
        if r["word_id"] in reviewed:
            old = control[r["word_id"]]
            for k in (
                "baseline",
                "documents",
                "signal",
                "one_document",
                "confirmed",
                "documents_only",
            ):
                if str(r[k]) != old[k]:
                    raise ValueError(f"Frozen control mismatch for {r['word_id']} {k}")
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "results"
        stage.mkdir()
        with (stage / "coverage.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        (stage / "report.json").write_text(json.dumps(report, indent=2) + "\n")
        check_inputs()
        _rename_exclusive(stage, output)


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
