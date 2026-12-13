"""Resealed but inconsistent CSVs must fail at the offline archive boundary."""

import hashlib
import json

import pytest

from classificator.evaluation.d1_archive import verify_archive
from tests.test_d1_ordinal import source_pack
from tests.test_d1_temperature import read, write


@pytest.fixture
def pack(tmp_path):
    return source_pack(tmp_path, [0.6, 0, 0, 0, 0.4])


def reseal(root, name, rows):
    write(root / name, rows)
    manifest = json.loads((root / "manifest.json").read_text())
    manifest["artifacts"][name] = hashlib.sha256((root / name).read_bytes()).hexdigest()
    (root / "manifest.json").write_text(json.dumps(manifest))


@pytest.mark.parametrize(
    "field,value",
    [
        ("word", "altă"),
        ("human_level", "4"),
        ("fold", "1"),
        ("d1_native", "2"),
        ("baseline", "2"),
        ("constant3", "2"),
        ("combined", "5"),
        ("d1_expected", "nan"),
    ],
)
def test_affine_replay_checks_frozen_inputs_and_fold_predictions(pack, field, value):
    inputs, saved = pack
    root = saved / "comparators/comparators"
    rows = read(root / "predictions.csv")
    assert rows[0][field] != value
    rows[0][field] = value
    reseal(root, "predictions.csv", rows)
    with pytest.raises(ValueError, match=field):
        verify_archive(root, inputs, inputs / "references.csv")


@pytest.mark.parametrize(
    "arm,field",
    [
        ("temperature", "q_L1"),
        ("temperature", "temperature"),
        ("bias", "bias_nll"),
        ("bias", "bias_p_L3"),
        ("bias", "selected_lambda"),
        ("bias", "d1_temperature"),
        ("ordinal", "ordinal_risk_L4"),
        ("ordinal", "d1_ordinal"),
    ],
)
def test_replay_checks_each_transformation_and_inherited_columns(pack, tmp_path, arm, field):
    from classificator.evaluation.d1_ordinal import evaluate_d1_ordinal

    inputs, saved = pack
    root = saved
    comparison = None
    if arm == "temperature":
        root = saved / "comparators"
    if arm == "ordinal":
        root = tmp_path / "out"
        comparison = saved
        evaluate_d1_ordinal(inputs, inputs / "references.csv", saved, root)
    rows = read(root / "predictions.csv")
    rows[-1][field] = "2" if rows[-1][field] != "2" else "3"
    reseal(root, "predictions.csv", rows)
    with pytest.raises(ValueError, match=field):
        verify_archive(root, inputs, inputs / "references.csv", comparison)


@pytest.mark.parametrize("defect", ["omitted", "duplicate", "changed", "extra_column"])
def test_severe_csv_is_exact_subset_of_predictions(pack, defect):
    inputs, saved = pack
    rows = read(saved / "severe-cases.csv")
    if defect == "omitted":
        rows.pop()
    elif defect == "duplicate":
        rows.append(rows[0])
    elif defect == "changed":
        rows[0]["word"] = "altă"
    else:
        rows[0]["extra"] = "1"
    reseal(saved, "severe-cases.csv", rows)
    with pytest.raises(ValueError, match="severe-cases.csv"):
        verify_archive(saved, inputs, inputs / "references.csv")


def test_publication_rejects_wrong_csv_even_before_first_manifest(tmp_path, monkeypatch):
    from pathlib import Path
    from classificator.evaluation.d1_calibration import evaluate_d1_calibration
    from tests.test_d1_temperature import fixture

    inputs = fixture(tmp_path / "in")
    original = Path.write_text

    def corrupt(path, *args, **kwargs):
        result = original(path, *args, **kwargs)
        if path.name == "fits.json":
            predictions = path.parent / "predictions.csv"
            rows = read(predictions)
            rows[0]["constant3"] = "1"
            write(predictions, rows)
        return result

    monkeypatch.setattr(Path, "write_text", corrupt)
    with pytest.raises(ValueError, match="constant3"):
        evaluate_d1_calibration(inputs, inputs / "references.csv", tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_resealed_unknown_prediction_column_rejected(pack):
    inputs, saved = pack
    rows = read(saved / "predictions.csv")
    rows[0]["unexpected"] = "1"
    reseal(saved, "predictions.csv", rows)
    with pytest.raises(ValueError, match="columns"):
        verify_archive(saved, inputs, inputs / "references.csv")


def test_invalid_saved_temperature_is_a_validation_error(pack):
    inputs, saved = pack
    root = saved / "comparators"
    fits = json.loads((root / "fits.json").read_text())
    fits["full150"]["inverse_temperature"] = 0
    (root / "fits.json").write_text(json.dumps(fits))
    manifest = json.loads((root / "manifest.json").read_text())
    manifest["artifacts"]["fits.json"] = hashlib.sha256(
        (root / "fits.json").read_bytes()
    ).hexdigest()
    (root / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="temperature"):
        verify_archive(root, inputs, inputs / "references.csv")


def test_probability_below_zero_is_not_roundoff(tmp_path):
    from classificator.evaluation.d1_temperature import evaluate_d1_temperature
    from tests.test_d1_temperature import fixture

    inputs = fixture(tmp_path / "in", [1, 0, 0, 0, 0], [1, 1, 1])
    root = tmp_path / "out"
    evaluate_d1_temperature(inputs, inputs / "references.csv", root)
    rows = read(root / "predictions.csv")
    assert float(rows[0]["q_L2"]) < 1e-14
    rows[0]["q_L2"] = "-1e-16"
    reseal(root, "predictions.csv", rows)
    severe = read(root / "severe-cases.csv")
    severe[0]["q_L2"] = "-1e-16"
    reseal(root, "severe-cases.csv", severe)
    with pytest.raises(ValueError, match="q_L2"):
        verify_archive(root, inputs, inputs / "references.csv")


def test_empty_severe_list_still_requires_exact_header(tmp_path):
    from classificator.evaluation.d1_calibration import evaluate_d1_calibration
    from tests.test_d1_temperature import fixture

    inputs = fixture(tmp_path / "in", [0, 0, 1, 0, 0], [3, 3, 3])
    root = tmp_path / "out"
    evaluate_d1_calibration(inputs, inputs / "references.csv", root)
    severe = root / "severe-cases.csv"
    assert read(severe) == []
    severe.write_text(severe.read_text().strip() + ",extra\n")
    manifest = json.loads((root / "manifest.json").read_text())
    manifest["artifacts"][severe.name] = hashlib.sha256(severe.read_bytes()).hexdigest()
    (root / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="severe-cases.csv"):
        verify_archive(root, inputs, inputs / "references.csv")
