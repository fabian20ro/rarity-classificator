"""Verify frozen occurrence-sense run, resource receipts and offline comparisons."""

import argparse
import hashlib
import re
import subprocess
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from classificator.evaluation.dataset import _read_csv, _sha256
from classificator.evaluation.semantic_campaign import _check_hashes, _save
from classificator.evaluation.d1_sense import sense_inputs, compare_sense_csv, QUESTION


def compare(run_dir, output_dir, *, implementation_revision=None):
    run, out = map(lambda p: Path(p).resolve(), (run_dir, output_dir))
    if out.exists():
        raise FileExistsError(out)
    sources = {}

    def read(path):
        sources[str(path)] = _sha256(path)
        return path.read_text()

    protocol = json.loads(read(run / "protocol.json"))
    paired = protocol["kind"] == "sense-pairs-v1"
    arm = "pairs" if paired else "sense"
    if protocol["kind"] not in {"occurrence-sense-v1", "sense-pairs-v1"} or protocol[
        "schedule"
    ] != [["all", arm]]:
        raise ValueError("Unexpected sense protocol")
    sources.update({str(run / k): v for k, v in protocol["inputs"].items()})
    protected = json.loads(read(run / "protected-inputs.json"))
    _check_hashes(
        {
            **sources,
            **protected,
            protocol["model_file"]: protocol["model_file_sha256"],
        }
    )
    revision = None
    if implementation_revision is None:
        _check_hashes(protocol["implementation"])
    else:
        if not re.fullmatch(r"[0-9a-f]{7,40}", implementation_revision):
            raise ValueError("Require explicit hexadecimal historical revision")
        root = Path(__file__).resolve().parents[1]
        revision = subprocess.check_output(
            ["git", "rev-parse", "--verify", implementation_revision + "^{commit}"],
            cwd=root,
            text=True,
        ).strip()
        for filename, digest in protocol["implementation"].items():
            relative = Path(filename).resolve().relative_to(root)
            content = subprocess.check_output(
                ["git", "show", revision + ":" + relative.as_posix()], cwd=root
            )
            if hashlib.sha256(content).hexdigest() != digest:
                raise ValueError("Historical code differs from frozen implementation")
    if paired:
        from classificator.evaluation.d1_sense_pairs import pair_inputs, QUESTION as pair_question

        projected, selected, inputs = pair_inputs(
            protocol["package_dir"], policy=protocol["policy"]
        )
        grid = projected
        question = pair_question
        budget_key = "request_id"
        record_key = "request_id"
        occurrence_count = sum(r["occurrences"] for r in selected)
        automatic = sum(r["occurrences"] for r in selected if not r["pair_calls"])
        forms = len({r["word_id"] for r in selected})
    else:
        projected, inputs = sense_inputs(protocol["package_dir"])
        grid = [r for r in projected if r["sense_map"]]
        question = QUESTION
        budget_key = "occurrence_id"
        record_key = "record_id"
        occurrence_count = len(projected)
        automatic = len(projected) - len(grid)
        forms = len({r["word_id"] for r in projected})
    frozen = json.loads(read(run / "frozen-requests.json"))
    if (
        projected != frozen
        or any(
            list(a["question"]["criteria"]) != list(b["question"]["criteria"])
            for a, b in zip(projected, frozen)
        )
        or json.loads(read(run / "questions" / (arm + ".json"))) != question
        or occurrence_count != protocol["occurrences"]
    ):
        raise ValueError("Frozen sense projection differs")
    budget_rows = _read_csv(run / "context-budget.csv", {budget_key, "bound"})
    budget = {r[budget_key]: int(r["bound"]) for r in budget_rows}
    if (
        len(grid) != protocol["max_requests"]
        or len(budget) != len(budget_rows)
        or set(budget) != {r[budget_key] for r in projected}
    ):
        raise ValueError("Context budget grid differs")
    load = json.loads(read(run / "load.json"))
    if any(load["load_config"][k] != v for k, v in protocol["runtime"].items()):
        raise ValueError("Loaded configuration differs")
    campaign = run / "campaigns/all" / arm
    config = json.loads(read(campaign / "manifest.json"))
    runtime = config["runtime"]
    runner = Path(__file__).resolve().with_name("run_d1_score_experiment.py")
    if (
        runtime["load_config"] != protocol["runtime"]
        or runtime["protocol_sha256"] != _sha256(run / "protocol.json")
        or runtime["runner_sha256"] != protocol["implementation"][str(runner)]
        or runtime["model_file_sha256"] != protocol["model_file_sha256"]
        or not runtime["runtime_inventory"]
        or config["model"] != protocol["model"]
    ):
        raise ValueError("Campaign runtime/model differs")
    tokens = []
    identity = None
    for row in grid:
        receipt = json.loads(read(campaign / "records" / (row[record_key] + ".json")))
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
            or count > budget[row[budget_key]]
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
        frozen_implementation_revision=revision,
        requests=len(grid),
        occurrences=occurrence_count,
        automatic_unclear=automatic,
        forms=forms,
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
        if paired:
            from classificator.evaluation.d1_sense_pairs import compare_pairs_csv

            prior = Path(protocol["baseline_run"])
            compare(
                prior,
                Path(temp) / "control-reverified",
                implementation_revision=protocol["baseline_revision"],
            )
            report = compare_pairs_csv(
                protocol["package_dir"],
                prior / "campaigns/all/sense",
                campaign,
                baselines[0],
                staged,
            )
        else:
            report = compare_sense_csv(protocol["package_dir"], campaign, baselines[0], staged)
        _check_hashes({**sources, **protected})
        _save(staged / "verification.json", verification)
        staged.rename(out)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--implementation-revision")
    args = parser.parse_args()
    result = compare(args.run, args.output, implementation_revision=args.implementation_revision)
    print(json.dumps(result["cohorts"], ensure_ascii=False, indent=2))
