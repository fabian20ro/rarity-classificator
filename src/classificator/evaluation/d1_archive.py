"""Verify relocated D1 CSV archives without following stored absolute paths."""

import json
import math
from pathlib import Path, PureWindowsPath

from .dataset import _sha256, _read_csv
from .d1_fits import verify_fits
from .d1_reporting import build_report, severe_rows

from .d1_predictions import (
    METHODS_BY_POLICY,
    AFFINE,
    BIAS,
    CHILD,
    ORDINAL,
    TEMPERATURE,
    affine,
    temperature,
    class_bias,
    ordinal,
    load_d1_evaluation_inputs,
    split_key,
)
from .judge_comparison import _indexed

# Historical research directories also contain unsealed audit material.
SUPPLEMENTS = {"audit.json", "audit.py", "test-check.log", "verification.json"}


def required_files(policy):
    """Top-level results shared by publication and verification."""
    files = {"report.json", "predictions.csv", "severe-cases.csv"}
    if policy != ORDINAL:
        files.add("fits.json")
    if policy != AFFINE:
        files.add("protocol.json")
    return files


def _unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"Duplicate manifest key: {key}")
        result[key] = value
    return result


def _check_inputs(recorded, sources, references_csv):
    # References can have a caller-selected filename. All other roles are fixed.
    remaining = dict(sources)
    refs = []
    for name, digest in recorded.items():
        role = PureWindowsPath(name).name
        if role in remaining and remaining[role] == digest:
            del remaining[role]
        else:
            refs.append(digest)
    if remaining or refs != [_sha256(Path(references_csv))]:
        raise ValueError("Frozen comparison provenance mismatch")


def _verify(root, sources, references_csv, expected=None, comparison_dir=None):
    if root.is_symlink() or any(p.is_symlink() for p in root.iterdir()):
        raise ValueError(f"Symlink in archive: {root}")
    receipt = root / "manifest.json"
    if not receipt.is_file():
        raise ValueError(f"Missing manifest: {root}")
    manifest = json.loads(receipt.read_text(), object_pairs_hook=_unique)
    policy = manifest["policy"]
    if policy not in (AFFINE, TEMPERATURE, BIAS, ORDINAL) or (expected and policy != expected):
        raise ValueError(f"Unexpected archive policy: {policy}")
    if comparison_dir is not None and policy != ORDINAL:
        raise ValueError("An external comparison is only valid for ordinal results")
    files = required_files(policy)
    if policy == AFFINE and "implementation" not in manifest:
        files.remove("severe-cases.csv")  # Pre-#96 affine export.
    external = None
    if policy == ORDINAL:
        if comparison_dir is None:
            raise ValueError("Ordinal archive requires its class-bias comparison")
        comparison = Path(comparison_dir)
        external = _verify(comparison, sources, references_csv, BIAS)
        sources = dict(sources)
        for name in ("predictions.csv", "manifest.json"):
            sources[name] = _sha256(comparison / name)
    _check_inputs(manifest["inputs"], sources, references_csv)
    allowed = files | {"manifest.json"}
    artifacts = {}
    if policy in CHILD:
        allowed.add("comparators")
        nested = _verify(root / "comparators", sources, references_csv, CHILD[policy])
        artifacts.update({"comparators/" + k: v for k, v in nested["artifacts"].items()})
        artifacts["comparators/manifest.json"] = _sha256(root / "comparators/manifest.json")
    extras = {p.name for p in root.iterdir()} - allowed
    supplements = set() if expected in CHILD.values() else SUPPLEMENTS
    if policy == AFFINE and not expected:
        supplements = supplements | {"inputs", "protocol.json"}
    if extras - supplements:
        raise ValueError(f"Unexpected files: {sorted(extras - supplements)}")
    for name in files:
        if not (root / name).is_file():
            raise ValueError(f"Missing artifact: {name}")
        artifacts[name] = _sha256(root / name)
    if manifest["artifacts"] != artifacts:
        invalid = set(artifacts) ^ set(manifest["artifacts"])
        invalid.update(k for k, v in artifacts.items() if manifest["artifacts"].get(k) != v)
        raise ValueError(f"Invalid artifacts: {sorted(invalid)}")
    if "protocol.json" in files:
        protocol = json.loads((root / "protocol.json").read_text(), object_pairs_hook=_unique)
        if protocol["inputs"] != manifest["inputs"] or protocol["policy"] != policy:
            raise ValueError(f"Inconsistent protocol: {root}")
    return dict(policy=policy, artifacts=artifacts, unverified=sorted(extras), comparison=external)


def verify_archive(directory, input_dir, references_csv, comparison_dir=None):
    """Check all sealed results against local sources, reporting unsealed supplements."""
    sources = {name: _sha256(Path(input_dir) / name) for name in ("features.csv", "inputs.json")}
    root = Path(directory)
    result = _verify(root, sources, references_csv, comparison_dir=comparison_dir)
    validate_results(root, result["policy"], input_dir, references_csv, comparison_dir)
    return result


def validate_results(root, policy, input_dir, references_csv, comparison_dir=None):
    """Replay saved parameters without training or writing any files."""
    rows, manifest = load_d1_evaluation_inputs(input_dir, references_csv)
    _replay(root, policy, rows, manifest["folds"], comparison_dir)


def _replay(root, policy, rows, folds, comparison_dir=None):
    if policy == ORDINAL:
        _replay(Path(comparison_dir), BIAS, rows, folds)
        for row in rows:
            ordinal(row)
    else:
        fits = json.loads((root / "fits.json").read_text(), object_pairs_hook=_unique)
        verify_fits(fits, policy, rows, folds, root / "fits.json")
        if policy == AFFINE:
            rows[:] = [affine(row, fits[split_key(row)]) for row in rows]
        else:
            _replay(root / "comparators", CHILD[policy], rows, folds)
            transform = temperature if policy == TEMPERATURE else class_bias
            for row in rows:
                transform(row, fits[split_key(row)])
    saved = _check_predictions(root, rows, policy)
    expected = build_report(policy, saved, folds)
    path = root / "report.json"
    actual = json.loads(path.read_text(), object_pairs_hook=_unique)
    _compare_report(actual, expected, str(path))


def _compare_report(actual, expected, path):
    if type(actual) is not type(expected):
        raise ValueError(f"{path}: inconsistent report type")
    if isinstance(expected, dict):
        if actual.keys() != expected.keys():
            raise ValueError(f"{path}: inconsistent keys {sorted(actual.keys() ^ expected.keys())}")
        for key, value in expected.items():
            _compare_report(actual[key], value, f"{path}.{key}")
    elif isinstance(expected, list):
        if len(actual) != len(expected):
            raise ValueError(f"{path}: inconsistent report length")
        for index, value in enumerate(expected):
            _compare_report(actual[index], value, f"{path}[{index}]")
    elif isinstance(expected, float):
        if not math.isfinite(actual) or not math.isclose(
            actual, expected, rel_tol=1e-12, abs_tol=1e-14
        ):
            raise ValueError(f"{path}: inconsistent report metric")
    elif actual != expected:
        raise ValueError(f"{path}: inconsistent report value")


def _check_predictions(root, expected, policy):
    saved = _indexed(root / "predictions.csv", set(expected[0]))
    if set(next(iter(saved.values()))) != set(expected[0]):
        raise ValueError(f"{root}: unexpected predictions.csv columns")
    if set(saved) != {row["word_id"] for row in expected}:
        raise ValueError(f"{root}: incorrect prediction coverage")
    for row in expected:
        actual = saved[row["word_id"]]
        for field, value in row.items():
            if not _matches(field, actual[field], value):
                raise ValueError(f"{root}: inconsistent {field} for word_id={row['word_id']}")

    severe = root / "severe-cases.csv"
    if severe.exists():
        actual = _read_csv(severe, set(expected[0]), exact=True)
        if actual != severe_rows(saved.values(), METHODS_BY_POLICY[policy]):
            raise ValueError(f"{severe}: inconsistent severe cases")
    return list(saved.values())


def _matches(field, text, expected):
    if not isinstance(expected, float):
        return text == ("" if expected is None else str(expected))
    try:
        value = float(text)
    except ValueError:
        return False
    if field.startswith(("q_L", "bias_p_L")) and not 0 <= value <= 1:
        return False
    return math.isfinite(value) and math.isclose(value, expected, rel_tol=1e-12, abs_tol=1e-14)
