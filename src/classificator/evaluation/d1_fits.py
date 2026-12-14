"""Check D1 fit membership and replay class-bias model selection."""

import math

from .d1_predictions import BIAS, bias_distribution, log_probabilities

LAMBDAS = [None, 10.0, 1.0, 0.1, 0.01]  # None = identity, strongest regularization.


def bias_loss(rows, bias):
    return math.fsum(
        bias_distribution(log_probabilities(r), bias)[1]
        - log_probabilities(r)[int(r["human_level"]) - 1]
        - bias[int(r["human_level"]) - 1]
        for r in rows
    ) / len(rows)


def best_candidate(losses):
    """First in the frozen strongest-first grid wins a numerical tie."""
    minimum = min(losses)
    return next(i for i, loss in enumerate(losses) if loss <= minimum + 1e-10)


def _check_loss(record, field, expected, path):
    actual = record.get(field)
    if (
        type(actual) is not float
        or not math.isfinite(actual)
        or not math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-14)
    ):
        raise ValueError(f"{path}.{field}: inconsistent loss")


def _members(record, field, expected, path):
    values = record.get(field) if isinstance(record, dict) else None
    if not isinstance(values, list) or not all(isinstance(value, str) for value in values):
        raise ValueError(f"{path}.{field}: expected a list of strings")
    actual = set(values)
    if actual != expected or len(actual) != len(values):
        raise ValueError(
            f"{path}.{field}: unexpected={sorted(actual - expected)}, "
            f"missing={sorted(expected - actual)}, duplicates={len(values) - len(actual)}"
        )


def _training(fit, rows, path):
    _members(fit, "train_ids", {r["word_id"] for r in rows}, path)
    _members(fit, "train_groups", {r["group"] for r in rows}, path)


def verify_fits(fits, policy, rows, folds, path):
    pilot = [row for row in rows if row["cohort"] == "150"]
    expected = {"full150": pilot}
    for fold in folds:
        expected[f"outer:{fold}"] = [row for row in pilot if row["fold"] != fold]
    if not isinstance(fits, dict) or fits.keys() != expected.keys():
        raise ValueError(f"{path}: inconsistent outer splits")
    for key, train in expected.items():
        location = f"{path}.{key}"
        record = fits[key]
        if policy == BIAS:
            _nested(record, train, location)
        else:
            _training(record, train, location)


def _nested(record, train, path):
    if not isinstance(record, dict):
        raise ValueError(f"{path}: invalid class-bias fit")
    _training(record.get("fit"), train, f"{path}.fit")
    selected = record.get("selected_lambda", "missing")
    if selected not in LAMBDAS or type(selected) not in (float, type(None)):
        raise ValueError(f"{path}: invalid selected_lambda")
    _penalty(record["fit"], selected, f"{path}.fit")
    candidates = record.get("candidates")
    if not isinstance(candidates, list) or len(candidates) != len(LAMBDAS):
        raise ValueError(f"{path}: incomplete candidates")
    folds = {row["fold"] for row in train}
    losses = []
    for index, (candidate, penalty) in enumerate(zip(candidates, LAMBDAS, strict=True)):
        location = f"{path}.candidates[{index}]"
        _penalty(candidate, penalty, location)
        splits = candidate.get("splits")
        if not isinstance(splits, dict) or splits.keys() != folds:
            raise ValueError(f"{location}: inconsistent inner splits")
        total = 0.0
        for fold in sorted(splits):
            split = splits[fold]
            inner = f"{location}.splits.{fold}"
            if not isinstance(split, dict):
                raise ValueError(f"{inner}: invalid split")
            fit = split.get("fit")
            _penalty(fit, penalty, inner)
            fitting = [row for row in train if row["fold"] != fold]
            validation = [row for row in train if row["fold"] == fold]
            _training(fit, fitting, f"{inner}.fit")
            _members(split, "validation_ids", {r["word_id"] for r in validation}, inner)
            bias = fit.get("bias")
            if (
                not isinstance(bias, list)
                or len(bias) != 5
                or not all(type(b) in (float, int) and math.isfinite(b) for b in bias)
            ):
                raise ValueError(f"{inner}: invalid bias vector")
            loss = bias_loss(validation, bias)
            _check_loss(split, "validation_nll", loss, inner)
            total += loss * len(validation)
        pooled = total / len(train)
        _check_loss(candidate, "inner_nll", pooled, location)
        losses.append(pooled)
    best = best_candidate(losses)
    if selected != LAMBDAS[best]:
        raise ValueError(f"{path}.selected_lambda: inconsistent selection")
    _check_loss(record, "selection_nll", losses[best], path)


def _penalty(record, expected, path):
    if (
        not isinstance(record, dict)
        or "lambda_" not in record
        or type(record["lambda_"]) is not type(expected)
        or record["lambda_"] != expected
    ):
        raise ValueError(f"{path}: inconsistent lambda_")
