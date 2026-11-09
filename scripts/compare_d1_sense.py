"""Verify frozen occurrence-sense run, resource receipts and offline comparisons."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from classificator.evaluation.dataset import _read_csv, _sha256
from classificator.evaluation.d1_compatibility import _check_hashes, _save
from classificator.evaluation.d1_sense import sense_inputs, compare_sense_csv, QUESTION


def compare(run_dir, output_dir):
    run, out = map(lambda p: Path(p).resolve(), (run_dir, output_dir))
    if out.exists():
        raise FileExistsError(out)
    sources = {}

    def read(path):
        sources[str(path)] = _sha256(path)
        return path.read_text()

    protocol = json.loads(read(run / "protocol.json"))
    if protocol["kind"] != "occurrence-sense-v1" or protocol["schedule"] != [["all", "sense"]]:
        raise ValueError("Unexpected sense protocol")
    sources.update({str(run / k): v for k, v in protocol["inputs"].items()})
    protected = json.loads(read(run / "protected-inputs.json"))
    _check_hashes(
        {
            **sources,
            **protected,
            **protocol["implementation"],
            protocol["model_file"]: protocol["model_file_sha256"],
        }
    )
    projected, inputs = sense_inputs(protocol["package_dir"])
    if (
        projected != json.loads(read(run / "frozen-requests.json"))
        or json.loads(read(run / "questions/sense.json")) != QUESTION
        or len(projected) != protocol["occurrences"]
    ):
        raise ValueError("Frozen sense projection differs")
    budget_rows = _read_csv(run / "context-budget.csv", {"occurrence_id", "bound"})
    budget = {r["occurrence_id"]: int(r["bound"]) for r in budget_rows}
    grid = [r for r in projected if r["sense_map"]]
    if (
        len(grid) != protocol["max_requests"]
        or len(budget) != len(budget_rows)
        or set(budget) != {r["occurrence_id"] for r in projected}
    ):
        raise ValueError("Context budget grid differs")
    load = json.loads(read(run / "load.json"))
    if any(load["load_config"][k] != v for k, v in protocol["runtime"].items()):
        raise ValueError("Loaded configuration differs")
    campaign = run / "campaigns/all/sense"
    config = json.loads(read(campaign / "manifest.json"))
    runtime = config["runtime"]
    runner = Path(__file__).resolve().with_name("run_d1_score_experiment.py")
    if (
        runtime["load_config"] != protocol["runtime"]
        or runtime["protocol_sha256"] != _sha256(run / "protocol.json")
        or runtime["runner_sha256"] != _sha256(runner)
        or runtime["model_file_sha256"] != protocol["model_file_sha256"]
        or not runtime["runtime_inventory"]
        or config["model"] != protocol["model"]
    ):
        raise ValueError("Campaign runtime/model differs")
    tokens = []
    identity = None
    for row in grid:
        receipt = json.loads(read(campaign / "records" / (row["record_id"] + ".json")))
        expected = dict(
            model=load["instance_id"],
            state=row["state"],
            questions=dict(compatibility=row["question"]),
        )
        if receipt["request"] != expected or receipt["status"] != "complete":
            raise ValueError("Failed/changed sense request")
        model = receipt["model_identity"]
        if (
            model["key"] != protocol["model"]
            or model["type"] != "decision"
            or len(model["loaded_instances"]) != 1
            or model["loaded_instances"][0]["id"] != load["instance_id"]
            or (identity is not None and identity != model)
        ):
            raise ValueError("Changed model identity")
        identity = model
        count = json.loads(receipt["response"])["usage"]["input_tokens"]
        if (
            type(count) is not int
            or not 0 < count < protocol["runtime"]["context_length"]
            or count > budget[row["occurrence_id"]]
        ):
            raise ValueError("Context budget exceeded")
        tokens.append(count)
    transfers = [json.loads(s) for s in read(run / "completed-transfers.jsonl").splitlines()]
    intent = [json.loads(s) for s in read(run / "transfers.jsonl").splitlines()]
    if (
        len(transfers) != len(grid)
        or len(intent) != len(grid)
        or any(t["status"] != 200 or t["finish"] < t["start"] for t in transfers)
        or any(a["finish"] > b["start"] for a, b in zip(transfers, transfers[1:]))
        or any(
            i["at"] != t["start"] or i["word"] != r["state"]["word"]
            for i, t, r in zip(intent, transfers, grid)
        )
    ):
        raise ValueError("Transfers incomplete, changed or overlapping")
    post = json.loads(read(run / "post-run.json"))
    if any(
        i["id"] == load["instance_id"]
        for m in post["models"]["models"]
        for i in m.get("loaded_instances", [])
    ):
        raise ValueError("Owned model still loaded")
    memories = [json.loads(s) for s in read(run / "memory.jsonl").splitlines()]
    preload = [m for m in memories if m["stage"] == "before-load"]
    before = [m for m in memories if m["stage"] == "before-request"]
    if (
        len(preload) != 1
        or len(before) != len(grid)
        or preload[0]["available_proxy_bytes"] < 12 * 2**30
        or preload[0]["os_free_proxy_bytes"] < 13.32 * 2**30
        or any(
            m["available_proxy_bytes"] < 2 * 2**30 or m["os_free_percentage"] < 10 for m in before
        )
    ):
        raise ValueError("Memory gates not met")
    qwen = run / "qwen-unloads.jsonl"
    unloads = len(read(qwen).splitlines()) if qwen.exists() else 0
    verification = dict(
        status="PASS",
        requests=len(grid),
        occurrences=len(projected),
        automatic_unclear=len(projected) - len(grid),
        forms=len({r["word_id"] for r in projected}),
        max_input_tokens=max(tokens),
        context_bound=protocol["context_budget_max"],
        sequential_nonoverlap=True,
        owned_model_unloaded=True,
        qwen_unloads=unloads,
        preload_available_gib=preload[0]["available_proxy_bytes"] / 2**30,
        min_request_available_gib=min(m["available_proxy_bytes"] for m in before) / 2**30,
        protected_inputs_unchanged=len(protected),
        audit_annotations_in_requests=False,
        sources=sources,
        implementation_sha256=_sha256(Path(__file__)),
    )
    baselines = [Path(p) for p in inputs if Path(p).name == "comparison.csv"]
    if len(baselines) != 1:
        raise ValueError("Require unique bound baseline")
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent, prefix=".sense-verified-") as temp:
        staged = Path(temp) / "result"
        report = compare_sense_csv(protocol["package_dir"], campaign, baselines[0], staged)
        _check_hashes({**sources, **protected})
        _save(staged / "verification.json", verification)
        staged.rename(out)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = compare(args.run, args.output)
    print(json.dumps(result["cohorts"], ensure_ascii=False, indent=2))
