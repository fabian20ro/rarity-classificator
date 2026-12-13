"""Freeze a bounded paired-sense pilot and archived control before model loading."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from classificator.evaluation.dataset import _write_csv, _sha256
from classificator.evaluation.semantic_campaign import _save, _check_hashes
from classificator.evaluation.d1_sense_pairs import pair_inputs, POLICY, QUESTION

if __package__:
    from .compare_d1_sense import compare
else:
    from compare_d1_sense import compare


def prepare(baseline_run, output_dir, *, baseline_revision=None):
    prior, out = map(lambda p: Path(p).resolve(), [baseline_run, output_dir])
    if out.exists():
        raise FileExistsError(out)
    old = json.loads((prior / "protocol.json").read_text())
    if old["kind"] != "occurrence-sense-v1":
        raise ValueError("Require occurrence Choice control")
    rows, selected, sources = pair_inputs(old["package_dir"])
    if not rows:
        raise ValueError("No inference pairs selected")
    budgets = []
    for row in rows:
        bound = (
            len(
                json.dumps(
                    dict(state=row["state"], questions=dict(compatibility=row["question"])),
                    ensure_ascii=True,
                ).encode()
            )
            + 2048
        )
        if bound >= old["runtime"]["context_length"]:
            raise ValueError("Pair exceeds context budget; no truncation")
        budgets.append(
            dict(
                request_id=row["request_id"],
                occurrence_id=row["occurrence_id"],
                variant=row["variant"],
                bound=bound,
            )
        )
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent, prefix=".prepare-pairs-") as tmp:
        stage = Path(tmp) / "run"
        (stage / "inputs/all").mkdir(parents=True)
        (stage / "questions").mkdir()
        control = compare(prior, stage / "control-proof", implementation_revision=baseline_revision)
        verification = json.loads((stage / "control-proof/verification.json").read_text())
        protected = {
            **json.loads((prior / "protected-inputs.json").read_text()),
            **sources,
            **control["inputs"],
            **verification["sources"],
        }
        vocab = {
            r["word_id"]: dict(word_id=r["word_id"], word=r["word"], type="N") for r in selected
        }
        _write_csv(
            stage / "inputs/all/vocabulary.csv", ["word_id", "word", "type"], list(vocab.values())
        )
        _write_csv(stage / "selection.csv", list(selected[0]), selected)
        _write_csv(stage / "context-budget.csv", list(budgets[0]), budgets)
        _save(stage / "questions/pairs.json", QUESTION)
        _save(stage / "frozen-requests.json", rows)
        _save(stage / "protected-inputs.json", protected)
        root = Path(__file__).resolve().parents[1]
        code = [
            *sorted((root / "src/classificator").rglob("*.py")),
            Path(__file__).resolve(),
            root / "scripts/compare_d1_sense.py",
            root / "scripts/run_d1_score_experiment.py",
        ]
        protocol = dict(
            schema=1,
            kind="sense-pairs-v1",
            schedule=[["all", "pairs"]],
            policy=POLICY,
            baseline_run=str(prior),
            baseline_revision=verification["frozen_implementation_revision"],
            max_requests=len(rows),
            pairs=len(rows) // 2,
            occurrences=sum(r["occurrences"] for r in selected),
            package_dir=old["package_dir"],
            context_budget_max=max(b["bound"] for b in budgets),
            **{k: old[k] for k in ["model", "model_file", "model_file_sha256", "runtime"]},
            generator_allow_connection_refused=True,
            gate="development only; no score or DB changes",
            inputs={str(p.relative_to(stage)): _sha256(p) for p in stage.rglob("*") if p.is_file()},
            implementation={str(p): _sha256(p) for p in code},
        )
        _check_hashes(protected)
        _save(stage / "protocol.json", protocol)
        stage.rename(out)
    return protocol


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--baseline-revision")
    args = parser.parse_args()
    result = prepare(args.baseline, args.output, baseline_revision=args.baseline_revision)
    print(
        json.dumps(
            {k: result[k] for k in ["pairs", "max_requests", "occurrences", "context_budget_max"]},
            indent=2,
        )
    )
