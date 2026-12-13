"""Offline grouped calibration of saved D1 Score distributions, never model/DB I/O."""

import json
import math
from pathlib import Path

from .d1_predictions import AFFINE, METHODS_BY_POLICY, affine, baseline, load_d1_evaluation_inputs
from . import d1_reporting as reporting
from .d1_publication import publication
from .frequency_calibration import _fit as fit_frequency
from .judge_comparison import _metrics

POLICY = AFFINE
METHODS = METHODS_BY_POLICY[POLICY]


def _affine(rows, features):
    # At most two predictors. Enumerate active sets for nonnegative least squares
    # with an unconstrained intercept; constants/collinearity use simpler sets.
    n = len(rows)
    means = {f: sum(r[f] for r in rows) / n for f in features}
    target = sum(r["human_level"] for r in rows) / n
    variance = {f: sum((r[f] - means[f]) ** 2 for r in rows) for f in features}
    covariance = {
        f: sum((r[f] - means[f]) * (r["human_level"] - target) for r in rows) for f in features
    }
    candidates = [{f: 0.0 for f in features}]
    for f in features:
        if variance[f] > 0:
            candidates.append(
                {g: max(0.0, covariance[f] / variance[f]) if g == f else 0.0 for g in features}
            )
    if len(features) == 2:
        a, b = features
        cross = sum((r[a] - means[a]) * (r[b] - means[b]) for r in rows)
        determinant = variance[a] * variance[b] - cross * cross
        if determinant > 1e-12 * variance[a] * variance[b]:
            slopes = {
                a: (covariance[a] * variance[b] - covariance[b] * cross) / determinant,
                b: (covariance[b] * variance[a] - covariance[a] * cross) / determinant,
            }
            if all(value >= 0 for value in slopes.values()):
                candidates.append(slopes)
    fitted = []
    for slopes in candidates:
        intercept = target - sum(slopes[f] * means[f] for f in features)
        loss = sum(
            (r["human_level"] - intercept - sum(slopes[f] * r[f] for f in features)) ** 2
            for r in rows
        )
        fitted.append(dict(intercept=intercept, coefficients=slopes, training_squared_error=loss))
    minimum = min(m["training_squared_error"] for m in fitted)
    tied = [m for m in fitted if m["training_squared_error"] <= minimum + 1e-12 * max(1, minimum)]
    return min(
        tied,
        key=lambda m: (
            sum(v > 0 for v in m["coefficients"].values()),
            tuple(-m["coefficients"][f] for f in features),
        ),
    )


def _run_split(train, heldout):
    observed = [(r["wordfreq"], r["human_level"]) for r in train if r["wordfreq"]]
    frequency = fit_frequency(observed) if observed else None

    training = [dict(r, baseline=baseline(r, frequency)) for r in train]
    models = dict(
        d1_calibrated=_affine(training, ["d1_expected"]),
        baseline_calibrated=_affine(training, ["baseline"]),
        combined=_affine(training, ["baseline", "d1_expected"]),
    )
    fit = dict(
        train_ids=[r["word_id"] for r in train],
        train_groups=sorted({r["group"] for r in train}),
        frequency=frequency,
        models=models,
    )
    return [affine(row, fit) for row in heldout], fit


def evaluate_d1_calibration(input_dir, references_csv, output_dir):
    """Frozen feature CSV + references -> OOF150 / full150-to50 CSVs and fit ledger."""
    implementation = reporting.implementation_hashes()
    metadata = dict(
        implementation_sha256=implementation[Path(__file__).name], implementation=implementation
    )
    with publication(output_dir, POLICY, input_dir, references_csv, metadata=metadata) as (
        staged,
        _,
    ):
        rows, manifest = load_d1_evaluation_inputs(input_dir, references_csv)
        pilot = [r for r in rows if r["cohort"] == "150"]
        challenge = [r for r in rows if r["cohort"] == "50"]
        fits, predictions = {}, []
        for fold in manifest["folds"]:
            result, fitted = _run_split(
                [r for r in pilot if r["fold"] != fold], [r for r in pilot if r["fold"] == fold]
            )
            predictions.extend(result)
            fits["outer:" + fold] = fitted
        result, fits["full150"] = _run_split(pilot, challenge)
        predictions.extend(result)
        predictions.sort(key=lambda r: (r["cohort"] != "150", int(r["word_id"])))
        report = dict(policy=POLICY, cohorts={}, paired={}, decisions={}, automatic_promotion=False)
        for cohort in ["150", "50"]:
            group = [r for r in predictions if r["cohort"] == cohort]
            subsets = reporting.subsets(group)
            report["paired"][cohort] = {
                m: reporting.paired(subsets, m, "baseline")
                for m in ["d1_calibrated", "baseline_calibrated", "combined"]
            }
            report["cohorts"][cohort] = reporting.metrics(subsets, METHODS)

        for candidate in ["d1_calibrated", "baseline_calibrated", "combined"]:
            primary = reporting.gate(report["cohorts"], candidate, "baseline")
            added = reporting.gate(report["cohorts"], candidate, "baseline_calibrated")
            report["decisions"][candidate] = dict(
                passes_vs_baseline=primary["passes"],
                adds_value_vs_baseline_calibrated=added["passes"],
                baseline_gate=primary,
                added_value_gate=added,
            )
        report["by_fold"] = {
            fold: {
                m: _metrics(
                    [r for r in predictions if r["cohort"] == "150" and r["fold"] == fold], m
                )
                for m in METHODS
            }
            for fold in manifest["folds"]
        }
        report["limitations"] = [
            "Reused development labels; 50 is an explored risk-selected challenge set, not independent validation.",
            "Wordfreq thresholds refitted inside each outer training fold; historical LOGO baseline is descriptive only.",
            "Meta-training baseline covariates are in-sample for the outer training set; all reported150 predictions remain out-of-fold.",
            "Squared-error fit and nonnegative coefficients fixed before results; no parameter search or loss tuning.",
            "No automatic promotion, new labels, model calls or database access.",
        ]
        reporting.write_predictions(staged, predictions, METHODS)
        for name, value in [("fits.json", fits), ("report.json", report)]:
            (staged / name).write_text(
                json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
            )
    return report
