"""Replay frozen inputs into a new directory. See protocol.md."""

import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation import d1_reporting as reporting
from classificator.evaluation.d1_documents import compare_documents
from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.dataset import _sha256

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "documents.csv"
POS = ROOT.parent / "2026-11-09-spacy-pos/comparison.csv"
SOURCE = ROOT.parent / "2026-12-14-d1-selective"
HASHES = {
    DOCS: "9d3b1e5cca13abd6bffae22d3bb22ec23b22ae6cd4410611181a4a41506829ac",
    POS: "6a6dae9c9f1e281ae5431507e615f54b6ebb221a9c98bc7264cbf273552c34be",
    SOURCE
    / "dec-predictions.csv": "8393f8a2571b23d4c69ee025beb11c11d1de5c7834e99ac35e0496b5263c38aa",
    SOURCE
    / "nov-predictions.csv": "5af673b3104e953fadf1fb371e6fcd2798bc603af82f58a79fe94b53409daaa9",
}


def check_inputs():
    for path, digest in HASHES.items():
        if _sha256(path) != digest:
            raise ValueError(f"Changed input {path.name}")


def replay(output):
    check_inputs()
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "results"
        stage.mkdir()
        for date in ("dec", "nov"):
            rows, metrics = compare_documents(SOURCE / f"{date}-predictions.csv", DOCS, POS)
            with (stage / f"{date}.csv").open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
            report = dict(
                automatic_promotion=False,
                gate=reporting.gate(metrics, "confirmed", "baseline"),
                cohorts={},
            )
            for cohort, methods in metrics.items():
                group = [r for r in rows if r["cohort"] == cohort]
                candidates = [r for r in group if r["signal"] != r["baseline"]]
                report["cohorts"][cohort] = dict(
                    coverage_by_count={
                        k: [sum(min(2, r["documents"]) == n for r in subset) for n in range(3)]
                        for k, subset in [("all", group), ("candidates", candidates)]
                    },
                    methods={
                        m: dict(
                            changes=sum(r[m] != r["baseline"] for r in group),
                            **reporting.paired({"all": group}, m, "baseline")["all"],
                            subsets={
                                s: {
                                    key: v[key]
                                    for key in ("n", "severe", "excess_error_total", "exact", "mae")
                                }
                                for s, v in subsets.items()
                            },
                        )
                        for m, subsets in methods.items()
                    },
                )
            (stage / f"{date}.json").write_text(
                json.dumps(report, indent=2, allow_nan=False) + "\n"
            )
        check_inputs()
        _rename_exclusive(stage, output)


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
