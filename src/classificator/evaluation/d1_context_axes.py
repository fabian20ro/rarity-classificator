"""Three independent Choice axes -> categorical decision and paired offline audit."""

from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .dataset import _read_csv, _write_csv, _sha256
from .d1_compatibility import (
    LABELS,
    compare_compatibility_csv,
    compatibility_metrics,
    _input_hashes,
    _check_hashes,
    _save,
)
from .d1_context_questions import AXES


def aggregate_axes(answers):
    if set(answers) != set(AXES) or any(a not in LABELS for a in answers.values()):
        raise ValueError("Require all three valid semantic axes")
    if "incompatible" in answers.values():
        return "incompatible"
    if all(a == "compatible" for a in answers.values()):
        return "compatible"
    return "unclear"


def compare_context_axes_csv(
    vocabulary_csv, package_dir, campaigns, baseline_vocabulary_csv, baseline_campaign, output_dir
):
    """Revalidate native receipts before paired aggregation; no axis-specific gold inferred."""
    if set(campaigns) != set(AXES):
        raise ValueError("Require exactly three axis campaigns")
    out = Path(output_dir)
    if out.exists():
        raise FileExistsError(out)
    hashes = {
        **_input_hashes(vocabulary_csv, package_dir),
        **_input_hashes(baseline_vocabulary_csv, package_dir),
    }
    for folder in [baseline_campaign, *campaigns.values()]:
        for path in Path(folder).rglob("*"):
            if path.is_file():
                hashes[str(path.resolve())] = _sha256(path)
    _check_hashes(hashes)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent, prefix=".axes-report-") as temp:
        stage = Path(temp) / "result"
        baseline = compare_compatibility_csv(
            baseline_vocabulary_csv, package_dir, baseline_campaign, stage / "joint"
        )
        tables = {}
        for axis in AXES:
            compare_compatibility_csv(
                vocabulary_csv, package_dir, campaigns[axis], stage / axis, variant=axis
            )
            tables[axis] = {
                r["context_id"]: r
                for r in _read_csv(stage / axis / "comparison.csv", {"context_id"})
            }
        originals = _read_csv(stage / "joint/comparison.csv", {"context_id"})
        expected = {r["context_id"] for r in originals}
        if any(set(table) != expected for table in tables.values()):
            raise ValueError("Context grids differ")
        rows = []
        for original in originals:
            cid = original["context_id"]
            shared = {
                k: original[k]
                for k in [
                    "context_id",
                    "word_id",
                    "word",
                    "cohort",
                    "reference",
                    "no_definitions",
                    "incomplete_pos",
                ]
            }
            if any(any(table[cid][k] != v for k, v in shared.items()) for table in tables.values()):
                raise ValueError("Context/reference/cohort identity differs")
            decisions = {axis: tables[axis][cid]["prediction"] for axis in AXES}
            rows.append(
                dict(
                    **shared,
                    baseline_prediction=original["prediction"],
                    prediction=aggregate_axes(decisions),
                    **{axis + "_prediction": decisions[axis] for axis in AXES},
                    **{
                        axis + "_p_" + label: tables[axis][cid]["p_" + label]
                        for axis in AXES
                        for label in LABELS
                    },
                )
            )

        def paired(group):
            old = [dict(r, prediction=r["baseline_prediction"]) for r in group]
            transitions = {a: {b: 0 for b in LABELS} for a in LABELS}
            for r in group:
                transitions[r["baseline_prediction"]][r["prediction"]] += 1
            counts = {}
            for reference, prefix in [
                ("compatible", "eligible"),
                ("incompatible", "rejected"),
                ("unclear", "unresolved"),
            ]:
                gained = sum(
                    r["reference"] == reference
                    and r["baseline_prediction"] != "compatible"
                    and r["prediction"] == "compatible"
                    for r in group
                )
                lost = sum(
                    r["reference"] == reference
                    and r["baseline_prediction"] == "compatible"
                    and r["prediction"] != "compatible"
                    for r in group
                )
                counts[
                    prefix + "_acceptances_" + ("gained" if prefix == "eligible" else "added")
                ] = gained
                counts[
                    prefix + "_acceptances_" + ("lost" if prefix == "eligible" else "removed")
                ] = lost
            return dict(
                baseline=compatibility_metrics(old),
                axes=compatibility_metrics(group),
                paired=counts,
                transitions=transitions,
            )

        report = dict(
            schema="semantic-three-axes-v1",
            reference=baseline["reference"],
            aggregation="any-incompatible-else-all-compatible-else-unclear",
            all=paired(rows),
            cohorts={
                c: paired([r for r in rows if r["cohort"] == c])
                for c in sorted({r["cohort"] for r in rows})
            },
            strata={
                k: paired([r for r in rows if r[k] == "True"])
                for k in ["no_definitions", "incomplete_pos"]
            },
            axis_counts={a: dict(Counter(r[a + "_prediction"] for r in rows)) for a in AXES},
            joint_axis_patterns=dict(
                Counter("/".join(r[a + "_prediction"] for a in AXES) for r in rows)
            ),
            promotion="none_development_diagnostic",
            inputs=hashes,
        )
        _check_hashes(hashes)
        _write_csv(stage / "comparison.csv", list(rows[0]), rows)
        _save(stage / "report.json", report)
        stage.rename(out)
    return report
