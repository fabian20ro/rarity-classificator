"""Fixed ordinal excess-error decoding; consumes saved comparisons, never fits."""

import json
from pathlib import Path

from . import d1_reporting as reporting
from .d1_publication import publication
from .d1_predictions import BIAS, ORDINAL, METHODS_BY_POLICY, load_d1_evaluation_inputs, ordinal
from .d1_archive import verify_archive
from .judge_comparison import _indexed

POLICY = ORDINAL
METHODS = METHODS_BY_POLICY[POLICY]


def _load(input_dir, references_csv, comparison_dir):
    _, manifest = load_d1_evaluation_inputs(input_dir, references_csv)
    comparison_dir = Path(comparison_dir)
    frozen = verify_archive(comparison_dir, input_dir, references_csv)
    if frozen["policy"] != BIAS:
        raise ValueError("Frozen comparison provenance mismatch")
    saved = _indexed(comparison_dir / "predictions.csv", set(METHODS[:-1]))
    return sorted(saved.values(), key=lambda r: (r["cohort"] != "150", int(r["word_id"]))), manifest


def evaluate_d1_ordinal(input_dir, references_csv, comparison_dir, output_dir):
    """Frozen feature/reference CSVs + saved comparisons -> label-free ordinal decisions."""
    with publication(
        output_dir,
        POLICY,
        input_dir,
        references_csv,
        comparison_dir=comparison_dir,
    ) as (
        staged,
        hashes,
    ):
        rows, manifest = _load(input_dir, references_csv, comparison_dir)
        protocol = dict(
            policy=POLICY,
            arm="A",
            distribution="native",
            fitted_parameters=0,
            loss="max(abs(action-label)-1,0)",
            tie_tolerance=1e-12,
            tie_break="closest to existing native lower median, then lower action",
            probability_preparation="normalize validated vector to sum1; no floor",
            cohort_sizes=manifest["cohort_sizes"],
            folds=manifest["folds"],
            inputs=hashes,
            implementation=reporting.implementation_hashes(),
        )
        for row in rows:
            ordinal(row)
        report = reporting.build_report(POLICY, rows, manifest["folds"])
        for name, value in [("protocol.json", protocol), ("report.json", report)]:
            (staged / name).write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")
        reporting.write_predictions(staged, rows, METHODS)
    return report
