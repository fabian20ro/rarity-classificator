"""Verify relocated D1 CSV archives without following stored absolute paths."""

import json
from pathlib import Path, PureWindowsPath

from .dataset import _sha256

AFFINE = "d1-monotone-affine-v3"
TEMPERATURE = "d1-relative-temperature-v1"
BIAS = "d1-regularized-class-bias-v1"
ORDINAL = "d1-fixed-ordinal-excess-v1"
CHILD = {BIAS: TEMPERATURE, TEMPERATURE: AFFINE}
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
    return _verify(Path(directory), sources, references_csv, comparison_dir=comparison_dir)
