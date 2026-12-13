"""Verify completed numeric-diagnostic receipts and analyze without human references."""

import argparse
import json
from pathlib import Path

from classificator.evaluation.dataset import _sha256, _read_csv, _write_csv
from classificator.evaluation.d1_numeric import (
    PROFILES,
    REPRESENTATIONS,
    numeric_inputs,
    analyze_numeric_csv,
)
from classificator.evaluation.judge_comparison import _indexed


def compare(run_dir, output_dir):
    run_dir, output_dir = map(lambda p: Path(p).resolve(), [run_dir, output_dir])
    if output_dir.exists():
        raise FileExistsError(output_dir)
    sources = {}

    def read_json(path):
        sources[str(path)] = _sha256(path)
        return json.loads(path.read_text())

    protocol = read_json(run_dir / "protocol.json")
    if protocol["kind"] != "numeric-v1":
        raise ValueError("Require numeric diagnostic")
    for name, digest in protocol["inputs"].items():
        path = run_dir / name
        if _sha256(path) != digest:
            raise ValueError("Frozen input changed")
        sources[str(path)] = digest
    for name, digest in protocol["implementation"].items():
        if _sha256(Path(name)) != digest:
            raise ValueError("Frozen implementation changed")
    protected = read_json(run_dir / "protected-inputs.json")
    for name, digest in protected.items():
        if _sha256(Path(name)) != digest:
            raise ValueError("Protected source changed")
    sample = _indexed(run_dir / "sample.csv", {"word", "cohort", "stratum"})
    arms = {f"{p}_{r}" for p in PROFILES for r in REPRESENTATIONS}
    schedule = protocol["schedule"]
    if len(schedule) != len(arms) or {tuple(s) for s in schedule} != {("sample", a) for a in arms}:
        raise ValueError("Incomplete schedule")
    if protocol["max_requests"] != len(sample) * len(arms):
        raise ValueError("Request budget mismatch")
    budget = {
        (str(r["word_id"]), r["arm"]): r["conservative_token_bound"]
        for r in read_json(run_dir / "context-budget.json")
    }
    load = read_json(run_dir / "load.json")
    rows = []
    question_identity = None
    for _, arm in schedule:
        items, evidence = numeric_inputs(
            run_dir / "inputs/sample/vocabulary.csv", protocol["package_dir"], arm
        )
        question = read_json(run_dir / "questions" / f"{arm}.json")
        if question_identity is not None and question != question_identity:
            raise ValueError("Questions differ across cases")
        question_identity = question
        path = run_dir / "campaigns/sample" / arm / "predictions.csv"
        sources[str(path)] = _sha256(path)
        predicted = _indexed(path, {"word", "status", "rarity_level"})
        if set(predicted) != set(sample):
            raise ValueError("Incomplete prediction grid")
        for item in items:
            wid = str(item.word_id)
            r = read_json(run_dir / "campaigns/sample" / arm / "records" / f"{wid}.json")
            expected = dict(
                model=load["instance_id"],
                state=dict(
                    word=item.word,
                    inventory_type=item.type,
                    form_contract=None,
                    evidence=evidence[item.word_id],
                ),
                questions=dict(rarity=question),
            )
            if (
                r["request"] != expected
                or r["status"] != "scored"
                or predicted[wid]["status"] != "scored"
                or predicted[wid]["word"] != item.word
            ):
                raise ValueError("Failed or changed diagnostic request/result")
            native = json.loads(r["response"])
            answer = native["answers"]["rarity"]
            if (
                answer["type"] != "score"
                or answer["legend"] != dict(zip("01234", question["criteria"]))
                or set(answer["probabilities"]) != set("01234")
            ):
                raise ValueError("Native score contract mismatch")
            p = [answer["probabilities"][str(k)] for k in range(5)]
            if any(type(x) not in {int, float} for x in p) or p != r["probabilities"]:
                raise ValueError("Probability receipt mismatch")
            if str(r["rarity_level"]) != predicted[wid]["rarity_level"]:
                raise ValueError("Prediction receipt mismatch")
            tokens = native["usage"]["input_tokens"]
            if (
                type(tokens) is not int
                or not 0 < tokens < protocol["runtime"]["context_length"]
                or tokens > budget[wid, arm]
            ):
                raise ValueError("Actual input exceeds context budget")
            profile, representation = arm.rsplit("_", 1)
            rows.append(
                dict(
                    word_id=wid,
                    word=item.word,
                    cohort=sample[wid]["cohort"],
                    profile=profile,
                    representation=representation,
                    level=r["rarity_level"],
                    input_tokens=tokens,
                    **{f"p_L{k + 1}": x for k, x in enumerate(p)},
                )
            )
    transfers = [
        json.loads(line)
        for line in (run_dir / "completed-transfers.jsonl").read_text().splitlines()
    ]
    intentions = (run_dir / "transfers.jsonl").read_text().splitlines()
    if (
        len(transfers) != len(rows)
        or len(intentions) != len(rows)
        or any(r["status"] != 200 for r in transfers)
        or any(a["finish"] > b["start"] for a, b in zip(transfers, transfers[1:]))
    ):
        raise ValueError("Transfers incomplete or overlapping")
    post = read_json(run_dir / "post-run.json")
    if any(
        i["id"] == load["instance_id"]
        for m in post["models"]["models"]
        for i in m.get("loaded_instances", [])
    ):
        raise ValueError("Owned model still loaded")
    if any(_sha256(Path(p)) != digest for p, digest in {**sources, **protected}.items()):
        raise ValueError("Inputs changed during verification")
    output_dir.mkdir(parents=True)
    _write_csv(output_dir / "distributions.csv", list(rows[0]), rows)
    report = analyze_numeric_csv(
        output_dir / "distributions.csv", run_dir / "sample.csv", output_dir / "report"
    )
    (output_dir / "verification.json").write_text(
        json.dumps(
            dict(
                status="PASS",
                requests=len(rows),
                forms=len(sample),
                max_input_tokens=max(r["input_tokens"] for r in rows),
                context_bound=protocol["context_budget_max"],
                sequential_nonoverlap=True,
                owned_model_unloaded=True,
                protected_inputs_unchanged=len(protected),
                human_reference_input=False,
                sources=sources,
                implementation_sha256=_sha256(Path(__file__)),
            ),
            indent=2,
        )
        + "\n"
    )
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.run, args.output), ensure_ascii=False, indent=2))
