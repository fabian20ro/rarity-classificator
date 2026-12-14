"""Recalculate archived reports even after their digest has been refreshed."""

import hashlib
import json

import pytest

from classificator.evaluation.d1_archive import verify_archive
from classificator.evaluation.d1_ordinal import evaluate_d1_ordinal
from tests.test_d1_ordinal import source_pack


def replace_report(root, payload):
    (root / "report.json").write_text(payload)
    manifest = json.loads((root / "manifest.json").read_text())
    manifest["artifacts"]["report.json"] = hashlib.sha256(payload.encode()).hexdigest()
    (root / "manifest.json").write_text(json.dumps(manifest))


@pytest.mark.parametrize(
    "arm,path",
    [
        ("affine", "cohorts.150.baseline.true5.severe"),
        ("affine", "decisions.combined.baseline_gate.passes"),
        ("temperature", "probability_metrics.50.temperature.brier"),
        ("temperature", "by_fold.0.d1_temperature.all.n"),
        ("bias", "paired.150.baseline.all.severe_avoided"),
        ("bias", "probability_metrics.150.native.nll"),
        ("bias", "decisions.baseline_gate.strict_improvement"),
        ("ordinal", "estimated_risk.50.d1_ordinal"),
        ("ordinal", "decisions.constant3_gate.passes"),
    ],
)
def test_resealed_report_disagrees_with_predictions(tmp_path, arm, path):
    inputs, saved = source_pack(tmp_path, [0.6, 0, 0, 0, 0.4])
    refs = inputs / "references.csv"
    roots = {
        "affine": saved / "comparators/comparators",
        "temperature": saved / "comparators",
        "bias": saved,
        "ordinal": tmp_path / "ordinal",
    }
    root = roots[arm]
    comparison = None
    if arm == "ordinal":
        comparison = saved
        evaluate_d1_ordinal(inputs, refs, saved, root)
    report = json.loads((root / "report.json").read_text())
    node = report
    *keys, field = path.split(".")
    for key in keys:
        node = node[key]
    old = node[field]
    node[field] = not old if isinstance(old, bool) else old + 1
    replace_report(root, json.dumps(report))
    with pytest.raises(ValueError, match=field):
        verify_archive(root, inputs, refs, comparison)


@pytest.mark.parametrize("defect", ["promotion", "matrix", "missing", "duplicate", "nonfinite"])
def test_strict_report_json_types_and_shape(tmp_path, defect):
    inputs, root = source_pack(tmp_path, [0.6, 0, 0, 0, 0.4])
    report = json.loads((root / "report.json").read_text())
    if defect == "promotion":
        report["automatic_promotion"] = 0
    if defect == "matrix":
        matrix = report["cohorts"]["50"]["baseline"]["all"]["confusion"]
        assert matrix[0][0] == 0
        matrix[0][0] = False
    if defect == "missing":
        del report["decisions"]
    if defect == "nonfinite":
        report["probability_metrics"]["150"]["class_bias"]["nll"] = float("nan")
    text = json.dumps(report)
    if defect == "duplicate":
        text = '{"automatic_promotion":true,' + text[1:]
    replace_report(root, text)
    with pytest.raises(ValueError):
        verify_archive(root, inputs, inputs / "references.csv")


def test_wrong_decision_blocks_publication(tmp_path, monkeypatch):
    from pathlib import Path
    from classificator.evaluation.d1_calibration import evaluate_d1_calibration
    from tests.test_d1_temperature import fixture

    inputs = fixture(tmp_path / "in")
    write = Path.write_text

    def change_decision(path, text, *args, **kwargs):
        if path.name == "report.json":
            report = json.loads(text)
            report["automatic_promotion"] = True
            text = json.dumps(report)
        return write(path, text, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", change_decision)
    with pytest.raises(ValueError, match="automatic_promotion"):
        evaluate_d1_calibration(inputs, inputs / "references.csv", tmp_path / "out")
    assert list(tmp_path.iterdir()) == [inputs]
