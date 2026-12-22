"""Rehearse score transitions in memory. Never synthesize post-write revisions."""

import csv
import json
from pathlib import Path
import sys
from classificator.evaluation.dataset import _sha256


def roundtrip(snapshot, inventory, apply, rollback):
    scores = {}
    versions = {}

    def key(r):
        return r["word_id"], r["word"], r["type"]

    for r in snapshot:
        scores[key(r)] = r["rarity_level"]
        versions[key(r)] = r["version"]
    original = scores.copy()
    target = {key(r): r["final_level"] for r in inventory}
    if (
        len(scores) != len(snapshot)
        or len(target) != len(inventory)
        or len({r["word_id"] for r in snapshot}) != len(snapshot)
    ):
        raise ValueError("Duplicate row")
    for r in apply:
        k = key(r)
        if (
            versions.get(k) != r["expected_version"]
            or scores.get(k) != r["expected_level"]
            or r["expected_level"] != "4"
            or r["proposed_level"] not in ("2", "3", "5")
        ):
            raise ValueError("Forward precondition failed")
        scores[k] = r["proposed_level"]
    if scores != target:
        raise ValueError("Candidate mismatch")
    for r in rollback:
        k = key(r)
        if (
            r["version_source"] != "committed_apply_receipt_required"
            or scores.get(k) != r["expected_level"]
            or r["restore_level"] != original.get(k)
            or r["restore_level"] == r["expected_level"]
        ):
            raise ValueError("Inverse precondition failed")
        scores[k] = r["restore_level"]
    if scores != original:
        raise ValueError("Incomplete restoration")


def verify(package, snapshot, expected_digest):
    manifest = package / "manifest.json"
    if _sha256(manifest) != expected_digest:
        raise ValueError("Unexpected package")
    meta = json.loads(manifest.read_text())

    def checked(p, digest):
        if _sha256(p) != digest:
            raise ValueError("Digest mismatch: " + p.name)

    checked(snapshot, meta["inputs"]["snapshot.csv"])
    for name in [
        "apply.csv",
        "rollback.csv",
        "inventory.csv",
        "held.csv",
        "human_guards.csv",
        "report.json",
    ]:
        checked(package / name, meta["outputs"][name])

    def read(path):
        with path.open(newline="") as stream:
            return list(csv.DictReader(stream))

    data = {
        name: read(package / (name + ".csv"))
        for name in ["inventory", "apply", "rollback"]
    }
    roundtrip(read(snapshot), **data)
    print("Verified score roundtrip", len(data["apply"]), len(data["inventory"]))


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
