"""One frozen offline comparison. No executor, live credentials or approval generation."""

from collections import Counter
import csv
from dataclasses import asdict
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from classificator.evaluation.dataset import _sha256, _write_csv
from classificator.run_csv_repository import RunCsvRepository
from classificator.tools.quality_audit import run_quality_audit

REVIEW = {"risk_review", "pos_review", "lexical_review"}


def indexed(rows):
    by_id = {r["word_id"]: r for r in rows}
    if len(by_id) != len(rows):
        raise ValueError("Duplicate ID")
    return by_id


def simulate(snapshot, proposed, flags, guards):
    source, inputs, held, human = map(indexed, (snapshot, proposed, flags, guards))
    if inputs.keys() != source.keys() or not human.keys() <= source.keys():
        raise ValueError("Inventory mismatch")
    if held != {i: r for i, r in inputs.items() if r["semantic_status"] in REVIEW}:
        raise ValueError("Incomplete review list")
    blocked = {r["word"] for r in flags}
    protected = {r["word"] for r in guards}
    scores = {}
    result = {"inventory": [], "apply": [], "rollback": []}
    for i, b in source.items():
        r = inputs[i]
        word = b["word"]
        identity = {k: b[k] for k in ("word_id", "word", "type")}
        old, new = b["rarity_level"], r["final_level"]
        if (
            any(r[k] != v for k, v in identity.items())
            or r["previous_level"] != old
            or r["snapshot_version"] != b["version"]
            or not b["version"].isdigit()
            or int(b["version"]) <= 0
            or r["upload_allowed"] != "0"
            or old not in set("12345")
        ):
            raise ValueError("Snapshot drift or invalid input")
        if r["protected"] != str(int(i in human)) or (word in protected) != (
            i in human
        ):
            raise ValueError("Human identity mismatch")
        if i in human and (
            old != human[i]["expected_level"]
            or new != old
            or any(human[i][k] != v for k, v in identity.items())
        ):
            raise ValueError("Human guard mismatch")
        if new != old and (
            old != "4"
            or new not in {"2", "3", "5"}
            or r["decision_source"] != "nemotron_fw"
        ):
            raise ValueError("Outside frozen 4 to 2/3/5 scope")
        if (i in held) != (word in blocked) or (i in held and (old, new) != ("4", "2")):
            raise ValueError("Partial or unexpected hold")
        if i in held:
            new = old
            r = dict(
                r, decision_source="snapshot", reason="semantic_hold", final_level=old
            )
        if scores.setdefault(word, new) != new:
            raise ValueError("Split exact form")
        result["inventory"].append(
            dict(r, proposal_level=inputs[i]["final_level"], batch_policy="hold55-v1")
        )
        if old != new:
            result["apply"].append(
                dict(
                    identity,
                    expected_level=old,
                    proposed_level=new,
                    expected_version=b["version"],
                    reason=r["reason"],
                )
            )
            result["rollback"].append(
                dict(
                    identity,
                    expected_level=new,
                    restore_level=old,
                    version_source="committed_apply_receipt_required",
                )
            )
    return result


def prepare(root, out):
    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    src = root / "nemotron-export255-2026-12-22"
    snapshot = root / "automatic-production-apply-2026-11-07/after/snapshot.csv"
    anchor = Path(__file__).resolve().parents[2] / "rarity-anchor-l1-ro.txt"
    hashes = {
        snapshot: "4fcd40e461015e270fa812d0323cafd2978747b3324b6306ad69202f437d8578",
        src
        / "results/inventory.csv": "4e3f98612104a5da564f1e84d815324ea35f0648e399591d0dafbdca3aa13fd6",
        src
        / "flagged_changes.csv": "606c29300fce39158c7201666434d52d53f4b8a3d83f583f7989f68cfb1b1ebd",
        root
        / "automatic-promotion-audit-2026-11-06/final/human-guards.csv": "223cdb0842a98d86ead0b90d8e7a11a7be731ae0b9e7e62e96b68846988c5f86",
        anchor: "f8f4bfb586ca403524e0185f3ccaec85ec6af15fbabd7c0dfa7593c2d113afc4",
    }

    def verify():
        for path, h in hashes.items():
            if _sha256(path) != h:
                raise ValueError("Source changed: " + path.name)

    verify()

    def read(path):
        with path.open(newline="") as stream:
            return list(csv.DictReader(stream))

    db, proposal, flags, human = [read(p) for p in hashes if p != anchor]
    data = simulate(db, proposal, flags, human)
    data.update(held=flags, human_guards=human)
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "batch"
        stage.mkdir()
        for name, rows in data.items():
            _write_csv(stage / (name + ".csv"), list(rows[0]), rows)

        def audit(path):
            return asdict(
                run_quality_audit(
                    candidate_csv=path,
                    reference_csv=snapshot,
                    anchor_l1_file=anchor,
                    min_l1_jaccard=0.7,
                    min_anchor_l1_precision=0.8,
                    min_anchor_l1_recall=0.8,
                    repo=RunCsvRepository(),
                )
            )

        quality = audit(stage / "inventory.csv")
        before = audit(snapshot)
        if (
            any(
                before[k] != quality[k]
                for k in ("anchor_precision", "anchor_recall", "l1_candidate_size")
            )
            or quality["l1_jaccard"] != 1
        ):
            raise ValueError("L1 regression")

        def totals(rows):
            return dict(ids=len(rows), forms=len({r["word"] for r in rows}))

        report = dict(
            policy="hold55-v1",
            mode="audit",
            upload_authorized=False,
            ready_to_apply=False,
            live_match_required=True,
            approval="pending",
            executor_compatible=False,
            previous=before,
            quality=quality,
            totals={k: totals(v) for k, v in data.items()},
            delta_ids=Counter(r["proposed_level"] for r in data["apply"]),
            delta_forms=Counter(
                {
                    k: len(
                        {r["word"] for r in data["apply"] if r["proposed_level"] == k}
                    )
                    for k in "235"
                }
            ),
        )
        (stage / "report.json").write_text(json.dumps(report, indent=2) + "\n")
        verify()
        manifest = dict(
            inputs={p.name: h for p, h in hashes.items()},
            outputs={p.name: _sha256(p) for p in sorted(stage.iterdir())},
        )
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        stage.rename(out)


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
