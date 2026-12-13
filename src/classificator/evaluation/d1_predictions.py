"""Frozen D1 inputs and deterministic predictions shared by fitting and archive replay."""

import json
import math
from pathlib import Path

from .dataset import _game_key, _sha256
from .judge_comparison import _indexed

AFFINE = "d1-monotone-affine-v3"
TEMPERATURE = "d1-relative-temperature-v1"
BIAS = "d1-regularized-class-bias-v1"
ORDINAL = "d1-fixed-ordinal-excess-v1"
CHILD = {BIAS: TEMPERATURE, TEMPERATURE: AFFINE}


_BASE = ["baseline", "d1_native", "d1_calibrated"]
_TEMPERATURE = [*_BASE, "d1_temperature"]
_BIAS = [*_TEMPERATURE, "d1_class_bias"]
METHODS_BY_POLICY = {
    AFFINE: ["historical_baseline", *_BASE, "baseline_calibrated", "combined", "constant3"],
    TEMPERATURE: _TEMPERATURE,
    BIAS: _BIAS,
    ORDINAL: [*_BIAS, "constant3", "d1_ordinal"],
}


def load_d1_evaluation_inputs(input_dir, references_csv):
    """Validate frozen evaluation CSVs without fitting or changing any data."""
    input_dir = Path(input_dir)
    manifest = json.loads((input_dir / "inputs.json").read_text())
    if (
        manifest["policy"] != AFFINE
        or manifest["arm"] != "A"
        or manifest["features_sha256"] != _sha256(input_dir / "features.csv")
    ):
        raise ValueError("Frozen feature manifest mismatch")
    features = _indexed(
        input_dir / "features.csv",
        {
            "word",
            "cohort",
            "group",
            "fold",
            "wordfreq",
            "historical_baseline",
            *[f"p_L{i}" for i in range(1, 6)],
        },
    )
    references = _indexed(Path(references_csv), {"word", "human_level"})
    if set(features) != set(references):
        raise ValueError("References must cover every frozen feature ID")
    if (
        set(manifest.get("cohort_sizes", {})) != {"150", "50"}
        or any(type(n) is not int or n <= 0 for n in manifest["cohort_sizes"].values())
        or any(
            sum(r["cohort"] == c for r in features.values()) != n
            for c, n in manifest["cohort_sizes"].items()
        )
    ):
        raise ValueError("Frozen cohort sizes mismatch")
    folds = manifest["folds"]
    if (
        len(folds) < 2
        or len(set(folds)) != len(folds)
        or any(not isinstance(f, str) or not f.isdigit() for f in folds)
        or set(folds) != {r["fold"] for r in features.values() if r["cohort"] == "150"}
    ):
        raise ValueError("Invalid frozen folds")
    rows = []
    partitions, families = {}, {}
    for wid, row in features.items():
        if set(row) != {
            "word_id",
            "word",
            "cohort",
            "group",
            "fold",
            "wordfreq",
            "historical_baseline",
            *[f"p_L{i}" for i in range(1, 6)],
        } or set(references[wid]) != {"word_id", "word", "human_level"}:
            raise ValueError("Unexpected fields; labels forbidden in features")
        if (
            not row["word"].strip()
            or not row["group"].strip()
            or row["cohort"] not in {"150", "50"}
            or (row["cohort"] == "50" and row["fold"] != "")
            or row["historical_baseline"] not in {"1", "2", "3", "4", "5"}
            or references[wid]["human_level"] not in {"1", "2", "3", "4", "5"}
        ):
            raise ValueError("Invalid level or partition")
        key = _game_key(row["word"])
        if key in families and families[key] != (row["cohort"], row["group"]):
            raise ValueError("Orthographic family crosses groups/cohorts")
        families[key] = (row["cohort"], row["group"])
        if references[wid]["word"] != row["word"]:
            raise ValueError("Exact form identity mismatch")
        partition = (row["cohort"], row["fold"])
        if row["group"] in partitions and partitions[row["group"]] != partition:
            raise ValueError("Lexical group crosses folds/cohorts")
        partitions[row["group"]] = partition
        p = [float(row[f"p_L{i}"]) for i in range(1, 6)]
        if any(not math.isfinite(v) or not 0 <= v <= 1 for v in p) or not math.isclose(
            sum(p), 1, abs_tol=1e-6
        ):
            raise ValueError("Invalid native probability distribution")
        frequency = float(row["wordfreq"]) if row["wordfreq"] else None
        if frequency is not None and (not math.isfinite(frequency) or not 0 <= frequency <= 1):
            raise ValueError("Invalid exact-form frequency")
        rows.append(
            dict(
                row,
                human_level=int(references[wid]["human_level"]),
                historical_baseline=int(row["historical_baseline"]),
                wordfreq=float(row["wordfreq"]) if row["wordfreq"] else None,
                d1_expected=sum(i * v for i, v in enumerate(p, 1)),
                d1_native=1 + sum(sum(p[k:]) > 0.5 for k in range(1, 5)),
            )
        )
    rows.sort(key=lambda r: int(r["word_id"]))
    return rows, manifest


def _predict(model, row):
    value = model["intercept"] + sum(b * row[f] for f, b in model["coefficients"].items())
    # Explicit lower tie, unlike Python banker's rounding.
    return max(1, min(5, math.ceil(value - 0.5)))


def baseline(row, frequency):
    return (
        1 + sum(row["wordfreq"] < t for t in frequency["thresholds"])
        if row["wordfreq"] and frequency
        else 4
    )


def affine(row, fit):
    row = dict(row, baseline=baseline(row, fit["frequency"]), constant3=3)
    row.update({name: _predict(model, row) for name, model in fit["models"].items()})
    return row


def split_key(row):
    return "outer:" + row["fold"] if row["cohort"] == "150" else "full150"


EPSILON = 1e-12
BETA_BOUNDS = (0.05, 20.0)


def log_probabilities(row):
    return [math.log(max(float(row[f"p_L{k}"]), EPSILON)) for k in range(1, 6)]


def temperature_distribution(logs, beta):
    return _softmax([beta * value for value in logs])


def _softmax(scaled):
    peak = max(scaled)
    weights = [math.exp(value - peak) for value in scaled]
    normalizer = math.fsum(weights)
    return [w / normalizer for w in weights], peak + math.log(normalizer)


def temperature(row, fitted):
    beta = fitted["inverse_temperature"]
    if not BETA_BOUNDS[0] <= beta <= BETA_BOUNDS[1]:
        raise ValueError("Invalid inverse temperature")
    probabilities, _ = temperature_distribution(log_probabilities(row), beta)
    row.update({f"q_L{k}": p for k, p in enumerate(probabilities, 1)})
    row["d1_temperature"] = 1 + sum(sum(probabilities[k:]) > 0.5 for k in range(1, 5))
    row["temperature"] = 1 / beta


def bias_distribution(logits, bias):
    return _softmax([v + b for v, b in zip(logits, bias, strict=True)])


def class_bias(row, fitted):
    p, normalizer = bias_distribution(log_probabilities(row), fitted["fit"]["bias"])
    row.update({f"bias_p_L{k}": v for k, v in enumerate(p, 1)})
    row["d1_class_bias"] = 1 + sum(sum(p[k:]) > 0.5 for k in range(1, 5))
    row["selected_lambda"] = (
        fitted["selected_lambda"] if fitted["selected_lambda"] is not None else "identity"
    )
    y = int(row["human_level"]) - 1
    row["bias_nll"] = normalizer - log_probabilities(row)[y] - fitted["fit"]["bias"][y]


def ordinal(row):
    p = [float(row[f"p_L{k}"]) for k in range(1, 6)]
    total = math.fsum(p)
    p = [v / total for v in p]
    risks = [
        math.fsum(prob * max(abs(k - y) - 1, 0) for y, prob in enumerate(p, 1)) for k in range(1, 6)
    ]
    candidates = [k for k in range(1, 6) if risks[k - 1] <= min(risks) + 1e-12]
    row["d1_ordinal"] = min(candidates, key=lambda k: (abs(k - int(row["d1_native"])), k))
    row.update({f"ordinal_risk_L{k}": v for k, v in enumerate(risks, 1)})
