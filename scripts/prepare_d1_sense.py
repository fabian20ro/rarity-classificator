"""Freeze occurrence-specific questions and conservative budgets before loading D1."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from classificator.evaluation.dataset import _read_csv, _write_csv, _sha256
from classificator.evaluation.semantic_campaign import _check_hashes, _save
from classificator.evaluation.d1_sense import sense_inputs, QUESTION


def prepare(prior_dir, package_dir, output_dir):
    prior, pack, out = map(lambda p: Path(p).resolve(), [prior_dir, package_dir, output_dir])
    if out.exists():
        raise FileExistsError(out)
    rows, sources = sense_inputs(pack)
    protocol_path = prior / "protocol.json"
    old = json.loads(protocol_path.read_text())
    if old["kind"] != "observed-pos-v1":
        raise ValueError("Require frozen observed-POS control")
    protected = json.loads((prior / "protected-inputs.json").read_text())
    _check_hashes(protected)
    _check_hashes({str(prior / p): h for p, h in old["inputs"].items()})
    lex = [p for p in sources if Path(p).name == "lexical.csv"]
    if len(lex) != 1 or protected.get(lex[0]) != sources[lex[0]]:
        raise ValueError("Historical lexical token budget refers to different source")
    historic = _read_csv(prior / "context-budget.csv", {"context_id", "historical_tokens"})
    counts = {r["context_id"]: int(r["historical_tokens"]) for r in historic}
    if (
        len(counts) != len(historic)
        or set(counts) != {r["context_id"] for r in rows}
        or any(t <= 0 for t in counts.values())
    ):
        raise ValueError("Historical budget grid differs")
    protected.update(sources)
    protected[str(protocol_path)] = _sha256(protocol_path)
    protected.update({str(prior / p): h for p, h in old["inputs"].items()})
    budgets = []
    for row in rows:
        extra = {k: v for k, v in row["state"].items() if k != "candidates"}
        # Historical input included every complete local sense; source hash checked above.
        # New wrappers/IDs/question/context use ASCII bytes as an upper token allowance.
        extra_bytes = (
            len(json.dumps(extra, ensure_ascii=True).encode()) + len(row["sense_map"]) * 32
        )
        question_bytes = len(json.dumps(row["question"], ensure_ascii=True).encode())
        bound = counts[row["context_id"]] + extra_bytes + question_bytes + 2048
        if row["sense_map"] and bound >= old["runtime"]["context_length"]:
            raise ValueError("Context budget exceeded; no candidate truncation")
        budgets.append(
            dict(
                occurrence_id=row["occurrence_id"],
                record_id=row["record_id"],
                context_id=row["context_id"],
                word_id=row["word_id"],
                candidates=len(row["sense_map"]),
                historical_tokens=counts[row["context_id"]],
                extra_bytes=extra_bytes,
                question_bytes=question_bytes,
                reserve=2048,
                bound=bound,
            )
        )
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent, prefix=".prepare-sense-") as tmp:
        stage = Path(tmp) / "run"
        (stage / "inputs/all").mkdir(parents=True)
        (stage / "questions").mkdir()
        vocab = {
            r["word_id"]: dict(word_id=r["word_id"], word=r["state"]["word"], type="N")
            for r in rows
        }
        _write_csv(
            stage / "inputs/all/vocabulary.csv", ["word_id", "word", "type"], list(vocab.values())
        )
        _write_csv(stage / "context-budget.csv", list(budgets[0]), budgets)
        _save(stage / "questions/sense.json", QUESTION)
        _save(stage / "protected-inputs.json", protected)
        _save(stage / "frozen-requests.json", rows)
        root = Path(__file__).resolve().parents[1]
        code = [
            *sorted((root / "src/classificator").rglob("*.py")),
            Path(__file__).resolve(),
            root / "scripts/run_d1_score_experiment.py",
            root / "scripts/compare_d1_sense.py",
        ]
        protocol = dict(
            schema=1,
            kind="occurrence-sense-v1",
            schedule=[["all", "sense"]],
            max_requests=sum(bool(r["sense_map"]) for r in rows),
            occurrences=len(rows),
            **{k: old[k] for k in ["model", "model_file", "model_file_sha256", "runtime"]},
            package_dir=str(pack),
            generator_allow_connection_refused=True,
            context_budget_max=max(b["bound"] for b in budgets if b["candidates"]),
            decoder="native-choice-argmax-ties-unclear-v1",
            candidate_policy="all-local-senses-no-POS-veto",
            no_candidates="automatic-unclear-no-request",
            aggregation="any-none-else-all-selected-else-unclear",
            gate="development-only; no score or DB changes",
            inputs={str(p.relative_to(stage)): _sha256(p) for p in stage.rglob("*") if p.is_file()},
            implementation={str(p): _sha256(p) for p in code},
        )
        _check_hashes(protected)
        _save(stage / "protocol.json", protocol)
        stage.rename(out)
    return protocol


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["prior", "package", "output"]:
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    result = prepare(args.prior, args.package, args.output)
    print(
        "Frozen requests:",
        result["max_requests"],
        "occurrences:",
        result["occurrences"],
        "bound:",
        result["context_budget_max"],
    )
