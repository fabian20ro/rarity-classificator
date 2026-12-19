"""Public paired eligibility comparison. Reference labels enter after collection."""

import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.d1_choice import decode_compatibility
from classificator.evaluation.d1_publication import _rename_exclusive

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "2026-12-19-d1-risk-transfer"
study = runpy.run_path(str(BASE / "transfer.py"))
read, write = study["read"], study["write"]


def validate(raw, targets):
    if (
        len(raw) != len(targets)
        or {r["context_id"] for r in raw} != targets.keys()
        or len({r["request"] for r in raw}) != len(raw)
    ):
        raise ValueError("Invalid prediction grid")
    predictions = []
    for r in raw:
        t = targets[r["context_id"]]
        probs = json.loads(r["probabilities"])
        labels = [f"S{i + 1}" for i in range(int(t["candidates"]))] + ["none_supported", "unclear"]
        answer = dict(type="choice", choice=max(probs, key=probs.get), probabilities=probs)
        choice, _ = decode_compatibility(
            json.dumps(dict(answers=dict(compatibility=answer))), labels=labels
        )
        if choice != r["choice"] or r["word"] != t["word"]:
            raise ValueError("Inconsistent prediction")
        predictions.append(
            dict(
                **r,
                probabilities_json=r["probabilities"],
                candidate_count=t["candidates"],
                status="complete",
            )
        )
    return predictions


def paired(rows):
    results = []
    for sample, items in [
        ("all", rows),
        ("new_host", [r for r in rows if r["shared_host"] == "0"]),
    ]:
        for group in ("all", "single", "multiple"):
            subset = [r for r in items if group == "all" or r["group"] == group]
            for label in ("eligible", "rejected"):
                own = [r for r in subset if r["decision"] == label]
                results.append(
                    dict(
                        sample=sample,
                        group=group,
                        decision=label,
                        n=len(own),
                        **{
                            outcome: sum(r["change"] == outcome for r in own)
                            for outcome in ("improved", "worse", "both_correct", "both_wrong")
                        },
                    )
                )
    return results


def replay(out):
    with TemporaryDirectory(dir=out.parent) as tmp:
        tmp = Path(tmp)
        study["replay"](tmp / "d1")
        for name in ("contexts.csv", "budgets.csv", "coverage.csv"):
            if (tmp / "d1" / name).read_bytes() != (BASE / "results" / name).read_bytes():
                raise ValueError("Changed D1 control")
        study["inventory"]["replay"](tmp / "inventory")
        targets = {
            r["context_id"]: r
            for r in read(tmp / "inventory/inventory.csv")
            if r["status"] == "proxy"
        }
        raw = study["inventory"]["checked"](
            HERE / "predictions.csv", (HERE / "predictions.sha256").read_text().strip()
        )
        predictions = validate(raw, targets)
        rows, coverage, budgets = study["evaluate"](
            targets, predictions, study["training"](tmp / "train")
        )
        old = {r["slot"]: r for r in read(tmp / "d1/contexts.csv")}
        for r in rows:
            d = old[r["slot"]]
            positive = r["decision"] == "eligible"
            before = int(d["accepted"]) == positive
            after = r["accepted"] == positive
            r["d1_choice"] = d["choice"]
            r["change"] = {
                (True, True): "both_correct",
                (False, False): "both_wrong",
                (False, True): "improved",
                (True, False): "worse",
            }[before, after]
        stage = tmp / "results"
        stage.mkdir()
        for name, items in [
            ("contexts", rows),
            ("paired", paired(rows)),
            ("coverage", coverage),
            ("budgets", budgets),
        ]:
            write(stage / (name + ".csv"), items)
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
