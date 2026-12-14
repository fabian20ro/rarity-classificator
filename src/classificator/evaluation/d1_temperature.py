"""Train-only relative temperature calibration of frozen D1 probability CSVs."""

import csv
import json
import math
from pathlib import Path

from .d1_calibration import evaluate_d1_calibration
from . import d1_reporting as reporting
from .d1_publication import publication
from .d1_predictions import (
    TEMPERATURE,
    METHODS_BY_POLICY,
    BETA_BOUNDS,
    EPSILON,
    split_key,
    temperature,
    log_probabilities,
    temperature_distribution,
)

POLICY = TEMPERATURE
METHODS = METHODS_BY_POLICY[POLICY]


def _nll(rows, beta):
    return math.fsum(
        temperature_distribution(log_probabilities(row), beta)[1]
        - beta * log_probabilities(row)[int(row["human_level"]) - 1]
        for row in rows
    ) / len(rows)


def _fit(rows):
    data = [(log_probabilities(r), int(r["human_level"]) - 1) for r in rows]

    def gradient(beta):
        return math.fsum(
            math.fsum(p * v for p, v in zip(temperature_distribution(logs, beta)[0], logs))
            - logs[y]
            for logs, y in data
        ) / len(data)

    low, high = BETA_BOUNDS
    if all(max(logs) == min(logs) for logs, _ in data):
        beta, location = 1.0, "flat"
    elif gradient(low) >= 0:
        beta, location = low, "lower_beta_bound"
    elif gradient(high) <= 0:
        beta, location = high, "upper_beta_bound"
    else:
        for _ in range(80):
            middle = (low + high) / 2
            if gradient(middle) < 0:
                low = middle
            else:
                high = middle
        beta, location = (low + high) / 2, "interior"
    return dict(
        train_ids=[r["word_id"] for r in rows],
        train_groups=sorted({r["group"] for r in rows}),
        inverse_temperature=beta,
        temperature=1 / beta,
        location=location,
        training_nll=_nll(rows, beta),
        native_training_nll=_nll(rows, 1),
        floored_training_values=sum(
            float(r[f"p_L{k}"]) < EPSILON for r in rows for k in range(1, 6)
        ),
    )


def evaluate_d1_temperature(input_dir, references_csv, output_dir):
    """Frozen v3 CSV inputs -> fold-isolated temperatures, distributions and comparisons."""
    input_dir = Path(input_dir)
    with publication(
        output_dir,
        POLICY,
        input_dir,
        references_csv,
    ) as (
        staged,
        inputs,
    ):
        protocol = dict(
            policy=POLICY,
            arm="A",
            epsilon=EPSILON,
            beta_bounds=BETA_BOUNDS,
            objective="mean NLL on train only",
            decoder="lower median; strict survival > 0.5",
            bisection_steps=80,
            flat_beta=1,
            training="frozen grouped CV150; full150 to challenge50",
            inputs=inputs,
            implementation=reporting.implementation_hashes(),
        )
        (staged / "protocol.json").write_text(json.dumps(protocol, indent=2) + "\n")
        evaluate_d1_calibration(input_dir, references_csv, staged / "comparators")
        with (staged / "comparators/predictions.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        pilot = [r for r in rows if r["cohort"] == "150"]
        folds = json.loads((input_dir / "inputs.json").read_text())["folds"]
        fits = {"outer:" + fold: _fit([r for r in pilot if r["fold"] != fold]) for fold in folds}
        fits["full150"] = _fit(pilot)
        for row in rows:
            temperature(row, fits[split_key(row)])
        report = reporting.build_report(POLICY, rows, folds)
        (staged / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
        reporting.write_predictions(staged, rows, METHODS)
        (staged / "fits.json").write_text(json.dumps(fits, indent=2, allow_nan=False) + "\n")
    return report
