"""Frozen partitions govern fit membership, even for resealed D1 archives."""

import hashlib
import json

import pytest

from classificator.evaluation.d1_archive import verify_archive
from tests.test_d1_ordinal import source_pack


@pytest.fixture
def pack(tmp_path):
    # Three pilot folds of five IDs each, then challenge IDs 16 and 17.
    return source_pack(tmp_path, [0.6, 0, 0, 0, 0.4])


def reseal(root, fits):
    path = root / "fits.json"
    path.write_text(json.dumps(fits))
    receipt = root / "manifest.json"
    manifest = json.loads(receipt.read_text())
    manifest["artifacts"]["fits.json"] = hashlib.sha256(path.read_bytes()).hexdigest()
    receipt.write_text(json.dumps(manifest))


@pytest.mark.parametrize("depth", [0, 1, 2], ids=["bias", "temperature", "affine"])
@pytest.mark.parametrize(
    "split,field,leak",
    [
        ("outer:0", "train_ids", "1"),
        ("outer:0", "train_groups", "g0"),
        ("full150", "train_ids", "16"),
        ("full150", "train_groups", "g15"),
    ],
)
def test_resealed_fit_cannot_substitute_heldout_member(pack, depth, split, field, leak):
    inputs, saved = pack
    root = saved.joinpath(*(["comparators"] * depth))
    fits = json.loads((root / "fits.json").read_text())
    fit = fits[split]["fit"] if depth == 0 else fits[split]
    assert leak not in fit[field]
    fit[field][0] = leak
    reseal(root, fits)
    with pytest.raises(ValueError, match=field):
        verify_archive(root, inputs, inputs / "references.csv")


@pytest.mark.parametrize(
    "outer,inner,field,leak",
    [
        ("outer:0", "1", "train_ids", "6"),
        ("outer:0", "1", "train_ids", "1"),
        ("outer:0", "1", "train_groups", "g5"),
        ("outer:0", "1", "validation_ids", "11"),
        ("outer:0", "1", "validation_ids", "1"),
        ("full150", "2", "validation_ids", "17"),
        ("full150", "2", "train_ids", "16"),
    ],
)
def test_every_inner_candidate_respects_both_holdouts(pack, outer, inner, field, leak):
    inputs, saved = pack
    fits = json.loads((saved / "fits.json").read_text())
    split = fits[outer]["candidates"][-1]["splits"][inner]
    values = split["validation_ids"] if field == "validation_ids" else split["fit"][field]
    assert leak not in values
    values[0] = leak
    reseal(saved, fits)
    with pytest.raises(ValueError, match=field):
        verify_archive(saved, inputs, inputs / "references.csv")


@pytest.mark.parametrize(
    "defect",
    [
        "missing_candidate",
        "duplicate_candidate",
        "missing_split",
        "extra_split",
        "wrong_penalty",
        "missing_outer",
        "extra_outer",
        "duplicate_id",
        "missing_group",
        "numeric_id",
        "missing_fit",
        "missing_candidates",
    ],
)
def test_fit_inventory_cannot_be_bypassed_by_incomplete_or_duplicate_records(pack, defect):
    inputs, saved = pack
    fits = json.loads((saved / "fits.json").read_text())
    outer = fits["outer:0"]
    candidates = outer["candidates"]
    splits = candidates[0]["splits"]
    if defect == "missing_candidate":
        candidates.pop()
    elif defect == "duplicate_candidate":
        candidates[-1] = candidates[0]
    elif defect == "missing_split":
        del splits["1"]
    elif defect == "extra_split":
        splits["0"] = splits["1"]
    elif defect == "wrong_penalty":
        splits["1"]["fit"]["lambda_"] = 10.0
    elif defect == "missing_outer":
        del fits["outer:2"]
    elif defect == "extra_outer":
        fits["outer:3"] = outer
    elif defect == "duplicate_id":
        outer["fit"]["train_ids"].append("6")
    elif defect == "missing_group":
        outer["fit"]["train_groups"].pop()
    elif defect == "numeric_id":
        outer["fit"]["train_ids"][0] = 6
    elif defect == "missing_fit":
        del splits["1"]["fit"]
    elif defect == "missing_candidates":
        del outer["candidates"]
    reseal(saved, fits)
    with pytest.raises(ValueError, match="fits.json"):
        verify_archive(saved, inputs, inputs / "references.csv")


def test_leak_diagnostic_identifies_split_and_unexpected_id(pack):
    inputs, saved = pack
    fits = json.loads((saved / "fits.json").read_text())
    fits["outer:1"]["fit"]["train_ids"].append("17")
    reseal(saved, fits)
    with pytest.raises(ValueError, match=r"outer:1\.fit\.train_ids.*17"):
        verify_archive(saved, inputs, inputs / "references.csv")


def test_final_fit_must_use_selected_candidate(pack):
    inputs, saved = pack
    fits = json.loads((saved / "fits.json").read_text())
    final = fits["full150"]["fit"]
    final["lambda_"] = 1.0 if final["lambda_"] is None else None
    reseal(saved, fits)
    with pytest.raises(ValueError, match="lambda_"):
        verify_archive(saved, inputs, inputs / "references.csv")


def test_contaminated_training_record_blocks_atomic_publication(tmp_path, monkeypatch):
    from pathlib import Path
    from classificator.evaluation.d1_calibration import evaluate_d1_calibration
    from tests.test_d1_temperature import fixture

    inputs = fixture(tmp_path / "in", labels=[1, 2, 3, 4, 5])
    write = Path.write_text

    def contaminate(path, text, *args, **kwargs):
        if path.name == "fits.json":
            fits = json.loads(text)
            fits["full150"]["train_ids"].append("16")
            text = json.dumps(fits)
        return write(path, text, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", contaminate)
    with pytest.raises(ValueError, match="full150.fit|full150.train_ids"):
        evaluate_d1_calibration(inputs, inputs / "references.csv", tmp_path / "out")
    assert list(tmp_path.iterdir()) == [inputs]


def test_ordinal_reuse_rejects_resealed_inner_contamination(pack, tmp_path):
    from classificator.evaluation.d1_ordinal import evaluate_d1_ordinal

    inputs, saved = pack
    fits = json.loads((saved / "fits.json").read_text())
    fits["full150"]["candidates"][0]["splits"]["0"]["validation_ids"].append("16")
    reseal(saved, fits)
    with pytest.raises(ValueError, match="validation_ids"):
        evaluate_d1_ordinal(inputs, inputs / "references.csv", saved, tmp_path / "out")
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("field", ["validation_nll", "inner_nll", "selection_nll"])
def test_resealed_candidate_losses_must_match_frozen_validation(pack, field):
    inputs, saved = pack
    fits = json.loads((saved / "fits.json").read_text())
    outer = fits["outer:1"]
    candidate = outer["candidates"][-1]
    record = {
        "selection_nll": outer,
        "inner_nll": candidate,
        "validation_nll": candidate["splits"]["0"],
    }[field]
    record[field] += 0.1
    reseal(saved, fits)
    with pytest.raises(ValueError, match=field):
        verify_archive(saved, inputs, inputs / "references.csv")


def test_resealed_selection_must_minimize_pooled_loss(pack):
    inputs, saved = pack
    fits = json.loads((saved / "fits.json").read_text())
    record = fits["full150"]
    worse = max(record["candidates"], key=lambda c: c["inner_nll"])
    assert worse["inner_nll"] > record["selection_nll"] + 1e-10
    record["selected_lambda"] = record["fit"]["lambda_"] = worse["lambda_"]
    record["selection_nll"] = worse["inner_nll"]
    reseal(saved, fits)
    with pytest.raises(ValueError, match="selected_lambda: inconsistent selection"):
        verify_archive(saved, inputs, inputs / "references.csv")


def test_resealed_nonfinite_inner_bias_fails_cleanly(pack):
    inputs, saved = pack
    fits = json.loads((saved / "fits.json").read_text())
    fits["outer:1"]["candidates"][0]["splits"]["0"]["fit"]["bias"][0] = float("nan")
    reseal(saved, fits)
    with pytest.raises(ValueError, match="bias vector"):
        verify_archive(saved, inputs, inputs / "references.csv")
