"""Offline D1 comparisons on frozen 150/50 predictions."""

from pathlib import Path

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
