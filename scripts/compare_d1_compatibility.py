"""Verify semantic pilot receipts/resources; join audit references offline only."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from classificator.evaluation.dataset import _read_csv, _sha256
from classificator.evaluation.d1_compatibility import (
    QUESTION,
    compatibility_inputs,
    compare_compatibility_csv,
    _check_hashes,
)


def compare(run_dir, output_dir):
    run, out = map(lambda p: Path(p).resolve(), (run_dir, output_dir))
    if out.exists():
        raise FileExistsError(out)
    sources = {}

    def read(path):
        sources[str(path)] = _sha256(path)
        return path.read_text()

    protocol = json.loads(read(run / "protocol.json"))
    if protocol["kind"] != "compatibility-v1" or protocol["schedule"] != [["all", "semantic"]]:
        raise ValueError("Unexpected semantic protocol")
    sources.update({str(run / k): v for k, v in protocol["inputs"].items()})
    protected = json.loads(read(run / "protected-inputs.json"))
    _check_hashes({**sources, **protected, **protocol["implementation"]})
    budget = {
        r["context_id"]: int(r["bound"])
        for r in _read_csv(run / "context-budget.csv", {"context_id", "bound"})
    }
    vocabulary = run / "inputs/all/vocabulary.csv"
    projected = compatibility_inputs(vocabulary, protocol["package_dir"])
    if len(projected) != protocol["max_requests"] or set(budget) != {
        r["context_id"] for r in projected
    }:
        raise ValueError("Context budget grid mismatch")
    load = json.loads(read(run / "load.json"))
    if any(load["load_config"][k] != v for k, v in protocol["runtime"].items()):
        raise ValueError("Loaded configuration differs")
    campaign = run / "campaigns/all/semantic"
    tokens = []
    identity = None
    for row in projected:
        receipt = json.loads(read(campaign / "records" / (row["context_id"] + ".json")))
        expected = dict(
            model=load["instance_id"], state=row["state"], questions=dict(compatibility=QUESTION)
        )
        if receipt["request"] != expected or receipt["status"] != "complete":
            raise ValueError("Failed or changed semantic request")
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
            or count > budget[row["context_id"]]
        ):
            raise ValueError("Context budget exceeded")
        tokens.append(count)
    transfers = [json.loads(s) for s in read(run / "completed-transfers.jsonl").splitlines()]
    intent = [json.loads(s) for s in read(run / "transfers.jsonl").splitlines()]
    if (
        len(transfers) != len(projected)
        or len(intent) != len(projected)
        or any(t["status"] != 200 or t["finish"] < t["start"] for t in transfers)
        or any(a["finish"] > b["start"] for a, b in zip(transfers, transfers[1:]))
        or any(
            i["at"] != t["start"] or i["word"] != r["state"]["word"]
            for i, t, r in zip(intent, transfers, projected)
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
        or len(before) != len(projected)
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
        requests=len(projected),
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
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent, prefix=".semantic-report-") as temp:
        staged = Path(temp) / "result"
        report = compare_compatibility_csv(vocabulary, protocol["package_dir"], campaign, staged)
        _check_hashes({**sources, **protected})
        (staged / "verification.json").write_text(json.dumps(verification, indent=2) + "\n")
        staged.rename(out)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = compare(args.run, args.output)
    print(json.dumps(result["all"], ensure_ascii=False, indent=2))
