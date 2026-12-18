"""Publish an offline snapshot. Optional local inventory audit."""

from collections import Counter
import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.combined_export import simulate_export, inventory_scope
from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.dataset import _sha256
from classificator.evaluation.judge_comparison import _indexed

ROOT = Path(__file__).resolve().parent.parent
COVERAGE = ROOT / "2026-12-14-d1-coverage"
SCORES = COVERAGE / "results/coverage.csv"
FEATURES = COVERAGE / "features.csv"
FLAGS = ROOT / "2026-12-16-definite-nouns/results/flags.csv"
CONTROLS = ROOT / "2026-12-16-combined/results/predictions.csv"


def replay(output, archive=None):
    hashes = {
        SCORES: "206ef80f81c088605d7aa58e87065d8e2ba7b8b8a1a9dcfd383e21f2cba1c48f",
        FEATURES: "8af92d159f7595e59cfe2bcadf4062591d065fe5eea1b5c5eb2bd833bcc1e08c",
        FLAGS: "6d181c221cfd1ebbd1227734dda6e696d4669f2533b5d870d905556c78e7aec5",
        CONTROLS: "50a7cc0a24bae93b351e3903577c9db15e4ea4ad4d610766941ceab8bca7d241",
    }
    if archive:
        inventory = archive / "conservative-export-2026-11-01/export/candidate.csv"
        fineweb = archive / "fineweb-2026-10-26/source/frequencies.csv"
        hashes[inventory] = "8860d689bfd607f472daf4c8deea71257a09e1baff4ea0002ebbf882d5542c2a"
        hashes[fineweb] = "46a3b31514fb1412d45ca17d5704f090dbd3bc90b9af3c176e93b159d95fc0e0"

    def check():
        for path, digest in hashes.items():
            if _sha256(path) != digest:
                raise ValueError(f"Changed input {path.name}")

    check()
    rows = simulate_export(SCORES, FEATURES, FLAGS, CONTROLS)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "results"
        stage.mkdir()
        target = stage / "export.csv"
        with target.open("x", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        report = dict(upload_allowed=False, export_sha256=_sha256(target), cohorts={})
        for cohort in ("reviewed", "unlabelled"):
            group = [r for r in rows if r["cohort"] == cohort]
            report["cohorts"][cohort] = dict(
                n=len(group),
                automatic_sources=Counter(r["automatic_source"] for r in group),
                evidence_gaps=Counter(r["evidence_gap"] for r in group if r["evidence_gap"]),
                automatic_changes=sum(r["automatic"] != r["baseline"] for r in group),
                final_changes=sum(r["final"] != r["baseline"] for r in group),
                overrides=sum(r["final"] != r["automatic"] for r in group),
            )
        if archive:
            saved = _indexed(
                inventory, {"word", "final_level", "baseline_level", "decision_source"}
            )
            for r in rows:
                old = saved[r["word_id"]]
                if (
                    old["word"] != r["word"]
                    or int(old["baseline_level"]) != r["baseline"]
                    or (old["decision_source"] == "human") != bool(r["human_level"])
                    or (r["human_level"] and int(old["final_level"]) != r["human_level"])
                ):
                    raise ValueError("Archived inventory mismatch")
            scope = inventory_scope(inventory, fineweb, {r["word"] for r in rows})
            (stage / "inventory.json").write_text(json.dumps(scope, indent=2) + "\n")
        (stage / "report.json").write_text(json.dumps(report, indent=2) + "\n")
        check()
        _rename_exclusive(stage, output)


if __name__ == "__main__":
    replay(*map(Path, sys.argv[1:]))
