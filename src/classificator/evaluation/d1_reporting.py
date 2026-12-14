"""Offline D1 comparisons on frozen 150/50 predictions."""

import math
from pathlib import Path

from .d1_predictions import (
    AFFINE,
    TEMPERATURE,
    BIAS,
    ORDINAL,
    EPSILON,
    METHODS_BY_POLICY,
    log_probabilities,
    temperature_distribution,
)

from .dataset import _sha256, _write_csv
from .judge_comparison import _metrics


def implementation_hashes():
    return {p.name: _sha256(p) for p in sorted(Path(__file__).parent.glob("*.py"))}


def _severe(row, method):
    return abs(int(row[method]) - int(row["human_level"])) >= 2


def severe_rows(rows, methods):
    return [row for row in rows if any(_severe(row, method) for method in methods)]


def write_predictions(directory, rows, methods):
    fields = list(rows[0])
    _write_csv(directory / "predictions.csv", fields, rows)
    severe = severe_rows(rows, methods)
    _write_csv(directory / "severe-cases.csv", fields, severe)


def metrics(groups, methods):
    return {
        method: {name: _metrics(rows, method) for name, rows in groups.items()}
        for method in methods
    }


def paired(groups, candidate, control):
    """Count transitions across the ±1 tolerance for the same forms."""
    result = {}
    for name, rows in groups.items():
        avoided = introduced = 0
        for row in rows:
            before, after = _severe(row, control), _severe(row, candidate)
            avoided += before and not after
            introduced += after and not before
        result[name] = dict(severe_avoided=avoided, severe_introduced=introduced)
    return result


def subsets(rows):
    return dict(
        all=rows,
        **{f"true{k}": [r for r in rows if int(r["human_level"]) == k] for k in [1, 4, 5]},
        wordfreq_missing=[r for r in rows if not r["wordfreq"] or float(r["wordfreq"]) == 0],
    )


def gate(cohorts, candidate, control):
    checks, better = {}, False
    for cohort, methods in cohorts.items():
        for subset in ["all", "true1", "true4", "true5"]:
            a, b = methods[candidate][subset], methods[control][subset]
            for metric in ["severe", "excess_error_total"]:
                checks[f"{cohort}:{subset}:{metric}"] = a[metric] <= b[metric] if a["n"] else None
                if subset == "all" and a[metric] < b[metric]:
                    better = True
    return dict(
        passes=all(v is not False for v in checks.values()) and better,
        strict_improvement=better,
        no_regression_checks=checks,
    )


def build_report(policy, rows, folds):
    """Derive all metrics from this experiment's predictions, including inherited controls."""
    if policy == AFFINE:
        return _affine(rows, folds)
    if policy == ORDINAL:
        return _ordinal(rows, folds)
    if policy in (TEMPERATURE, BIAS):
        return _probability_report(policy, rows, folds)
    raise ValueError(f"Unknown D1 reporting policy: {policy}")


def _fold_metrics(rows, folds, methods):
    result = {}
    for fold in folds:
        group = [r for r in rows if r["cohort"] == "150" and r["fold"] == fold]
        result[fold] = {m: _metrics(group, m) for m in methods}
    return result


def _affine(predictions, folds):
    methods = METHODS_BY_POLICY[AFFINE]
    report = dict(policy=AFFINE, cohorts={}, paired={}, decisions={}, automatic_promotion=False)
    for cohort in ["150", "50"]:
        group = [r for r in predictions if r["cohort"] == cohort]
        groups = subsets(group)
        report["paired"][cohort] = {
            m: paired(groups, m, "baseline")
            for m in ["d1_calibrated", "baseline_calibrated", "combined"]
        }
        report["cohorts"][cohort] = metrics(groups, methods)

    for candidate in ["d1_calibrated", "baseline_calibrated", "combined"]:
        primary = gate(report["cohorts"], candidate, "baseline")
        added = gate(report["cohorts"], candidate, "baseline_calibrated")
        report["decisions"][candidate] = dict(
            passes_vs_baseline=primary["passes"],
            adds_value_vs_baseline_calibrated=added["passes"],
            baseline_gate=primary,
            added_value_gate=added,
        )
    report["by_fold"] = _fold_metrics(predictions, folds, methods)
    report["limitations"] = [
        "Reused development labels; 50 is an explored risk-selected challenge set, not independent validation.",
        "Wordfreq thresholds refitted inside each outer training fold; historical LOGO baseline is descriptive only.",
        "Meta-training baseline covariates are in-sample for the outer training set; all reported150 predictions remain out-of-fold.",
        "Squared-error fit and nonnegative coefficients fixed before results; no parameter search or loss tuning.",
        "No automatic promotion, new labels, model calls or database access.",
    ]
    return report


def _probability_report(policy, rows, folds):
    methods = METHODS_BY_POLICY[policy]
    candidate = methods[-1]
    rows = [dict(r, **{k: int(r[k]) for k in [*methods, "human_level"]}) for r in rows]
    report = dict(
        policy=policy, cohorts={}, paired={}, probability_metrics={}, automatic_promotion=False
    )
    for cohort in ["150", "50"]:
        group = [r for r in rows if r["cohort"] == cohort]
        groups = subsets(group)
        report["cohorts"][cohort] = metrics(groups, methods)
        report["paired"][cohort] = {
            control: paired(groups, candidate, control) for control in methods[:-1]
        }
        probability = {}
        for name, prefix in [("native", "p"), ("temperature", "q")]:
            losses, briers = [], []
            for r in group:
                beta = 1 if name == "native" else 1 / float(r["temperature"])
                logs = log_probabilities(r)
                losses.append(
                    temperature_distribution(logs, beta)[1] - beta * logs[r["human_level"] - 1]
                )
                probs = (
                    temperature_distribution(logs, 1)[0]
                    if prefix == "p"
                    else [float(r[f"q_L{k}"]) for k in range(1, 6)]
                )
                briers.append(
                    sum((p - (r["human_level"] == k)) ** 2 for k, p in enumerate(probs, 1))
                )
            probability[name] = dict(
                n=len(group),
                nll=math.fsum(losses) / len(group),
                brier=math.fsum(briers) / len(group),
            )
        probability["floored_values"] = sum(
            float(r[f"p_L{k}"]) < EPSILON for r in group for k in range(1, 6)
        )
        if policy == BIAS:
            probability["class_bias"] = dict(
                n=len(group),
                nll=math.fsum(float(r["bias_nll"]) for r in group) / len(group),
                brier=math.fsum(
                    sum(
                        (float(r[f"bias_p_L{k}"]) - (r["human_level"] == k)) ** 2
                        for k in range(1, 6)
                    )
                    for r in group
                )
                / len(group),
            )
        report["probability_metrics"][cohort] = probability
    report["decisions"] = dict(baseline_gate=gate(report["cohorts"], candidate, "baseline"))
    if policy == BIAS:
        report["limitations"] = [
            "Bias changes class rankings; temperature fixed1, no joint scaling fit.",
            "Lambda selection uses pooled inner OOF NLL only. NLL is not ordinal severe-error cost.",
            "Native predictions unchanged; identity uses fixed probability floor and normalization.",
            "Reused development150 and risk-selected50; no true1 in real50, no population estimate.",
            "No automatic promotion, model calls, new labels or database access.",
        ]
    else:
        report["limitations"] = [
            "Temperature is relative to saved probabilities, not a runtime or sampling setting.",
            "NLL fitting does not optimize ordinal severe errors. No class order reversal is possible.",
            "Native probability metrics use fixed epsilon floor and renormalization; native predictions remain original.",
            "150 and risk-selected50 are reused development labels. No true1 in real50; no population estimate.",
            "No automatic promotion, new labels, model calls or database access.",
        ]
    pilot = [r for r in rows if r["cohort"] == "150"]
    report["by_fold"] = {
        fold: metrics(subsets([r for r in pilot if r["fold"] == fold]), methods) for fold in folds
    }
    return report


def _ordinal(rows, folds):
    methods = METHODS_BY_POLICY[ORDINAL]
    rows = [dict(r, **{k: int(r[k]) for k in [*methods, "human_level"]}) for r in rows]
    report = dict(
        policy=ORDINAL,
        cohorts={},
        paired={},
        estimated_risk={},
        fitted_parameters=0,
        automatic_promotion=False,
    )
    for cohort in ["150", "50"]:
        group = [r for r in rows if r["cohort"] == cohort]
        groups = subsets(group)
        report["cohorts"][cohort] = metrics(groups, methods)
        report["paired"][cohort] = {
            control: paired(groups, "d1_ordinal", control) for control in methods[:-1]
        }
        report["estimated_risk"][cohort] = {
            m: math.fsum(float(r[f"ordinal_risk_L{r[m]}"]) for r in group) / len(group)
            for m in ["d1_native", "constant3", "d1_ordinal"]
        }
    report["decisions"] = {
        control + "_gate": gate(report["cohorts"], "d1_ordinal", control)
        for control in ["baseline", "constant3"]
    }
    report["by_fold"] = _fold_metrics(rows, folds, methods)
    report["limitations"] = [
        "Minimizes expected excess beyond tolerance1, not binary probability of an error>=2.",
        "Expected costs rely on D1 probabilities, not validated confidence estimates.",
        "Ordinal decoder uses native probabilities only; all comparators frozen, no fit or tuning.",
        "Reused development150 and risk-selected50, no true1 in real50; no population estimate.",
        "No automatic promotion, new labels, model calls or database access.",
    ]
    return report
