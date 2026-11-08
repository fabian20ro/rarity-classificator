"""Freeze all audited witnesses for a sequential, label-free semantic Choice pilot."""

import argparse
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from classificator.evaluation.dataset import _sha256, _vocabulary, _write_csv
from classificator.evaluation.d1_compatibility import (
    compatibility_question,
    compatibility_inputs,
    _input_hashes,
    _check_hashes,
)


def prepare(
    prior_dir,
    package_dir,
    output_dir,
    *,
    axes=False,
    observed=False,
    baseline_dir=None,
    baseline_revision=None,
):
    from classificator.evaluation.d1_context_questions import AXES

    if axes and observed:
        raise ValueError("Select one experiment mode")
    named = axes or observed
    variants = ["observed_pos"] if observed else list(AXES) if axes else ["joint"]
    questions = {v: compatibility_question(v) for v in variants}
    prior_dir, package_dir, output_dir = map(
        lambda p: Path(p).resolve(), (prior_dir, package_dir, output_dir)
    )
    if named and (baseline_dir is None or baseline_revision is None):
        raise ValueError("Axes require a frozen baseline directory and explicit code revision")
    if output_dir.exists():
        raise FileExistsError(output_dir)
    protected = json.loads((prior_dir / "protected-inputs.json").read_text())
    prior_path = prior_dir / "protocol.json"
    protected[str(prior_path)] = _sha256(prior_path)
    prior = json.loads(prior_path.read_text())
    if prior["kind"] != "usage-v1":
        raise ValueError("Require matched lexical usage experiment")
    protected.update({str(prior_dir / k): v for k, v in prior["inputs"].items()})
    if named:
        baseline_dir = Path(baseline_dir).resolve()
        protected.update({str(p): _sha256(p) for p in baseline_dir.rglob("*") if p.is_file()})
        baseline = json.loads((baseline_dir / "protocol.json").read_text())
        if not re.fullmatch(r"[0-9a-f]{7,40}", baseline_revision):
            raise ValueError("Require explicit hexadecimal baseline revision")
        if any(baseline.get(k) != prior[k] for k in ["model", "model_file_sha256", "runtime"]):
            raise ValueError("Baseline model/runtime configuration differs")
        if baseline["kind"] != ("context-axes-v1" if observed else "compatibility-v1"):
            raise ValueError("Require matching semantic baseline kind")
    _check_hashes(protected)
    vocabulary = []
    cohorts = {}
    for path in sorted((prior_dir / "inputs").glob("*/vocabulary.csv")):
        protected[str(path)] = _sha256(path)
        for row in _vocabulary(path):
            if row["word_id"] in cohorts:
                raise ValueError("Duplicate cohort word")
            cohorts[row["word_id"]] = path.parent.name
            vocabulary.append(row)
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output_dir.parent, prefix=".prepare-semantic-") as temp:
        staged = Path(temp) / "run"
        folder = staged / "inputs/all"
        folder.mkdir(parents=True)
        vocab = folder / "vocabulary.csv"
        _write_csv(vocab, ["word_id", "word", "type"], vocabulary)
        sources = _input_hashes(vocab, package_dir)
        protected.update({k: v for k, v in sources.items() if k != str(vocab)})
        rows = compatibility_inputs(vocab, package_dir)
        if named:
            saved = baseline_dir / (
                "campaigns/all/spelling/records" if observed else "campaigns/all/semantic/records"
            )
            if {p.stem for p in saved.glob("*.json")} != {r["context_id"] for r in rows}:
                raise ValueError("Baseline context grid differs")
            for row in rows:
                receipt = json.loads((saved / (row["context_id"] + ".json")).read_text())
                if receipt["request"]["state"] != row["state"]:
                    raise ValueError("Baseline evidence differs")
        budgets = []
        question_bytes = max(
            len(json.dumps(q, ensure_ascii=True).encode()) for q in questions.values()
        )
        for row in rows:
            wid = str(row["word_id"])
            receipt_path = prior_dir / "campaigns" / cohorts[wid] / "A/records" / (wid + ".json")
            protected[str(receipt_path)] = _sha256(receipt_path)
            receipt = json.loads(receipt_path.read_text())
            if (
                receipt["request"]["state"]["word"] != row["state"]["word"]
                or receipt["request"]["state"]["evidence"] != row["state"]["lexical"]
            ):
                raise ValueError("Historical lexical input differs")
            tokens = json.loads(receipt["response"])["usage"]["input_tokens"]
            if type(tokens) is not int or tokens <= 0:
                raise ValueError("Invalid token count")
            context_bytes = len(json.dumps(row["state"]["context"], ensure_ascii=True).encode())
            bound = tokens + question_bytes + context_bytes + 2048
            if bound >= prior["runtime"]["context_length"]:
                raise ValueError("Context budget exceeded; no truncation")
            budgets.append(
                dict(
                    context_id=row["context_id"],
                    word_id=wid,
                    cohort=cohorts[wid],
                    historical_tokens=tokens,
                    question_bytes=question_bytes,
                    context_bytes=context_bytes,
                    reserve=2048,
                    bound=bound,
                )
            )
        (staged / "questions").mkdir()
        for variant, question in questions.items():
            name = variant if named else "semantic"
            (staged / "questions" / (name + ".json")).write_text(
                json.dumps(question, ensure_ascii=False, indent=2) + "\n"
            )
        _write_csv(staged / "context-budget.csv", list(budgets[0]), budgets)
        _check_hashes(protected)
        (staged / "protected-inputs.json").write_text(json.dumps(protected, indent=2) + "\n")
        root = Path(__file__).resolve().parents[1]
        code = [
            *sorted((root / "src/classificator").rglob("*.py")),
            Path(__file__).resolve(),
            root / "scripts/run_d1_score_experiment.py",
        ]
        protocol = dict(
            schema=1,
            kind="observed-pos-v1"
            if observed
            else "context-axes-v1"
            if axes
            else "compatibility-v1",
            schedule=[["all", v] for v in variants] if named else [["all", "semantic"]],
            max_requests=len(rows) * len(variants),
            model=prior["model"],
            model_file=prior["model_file"],
            model_file_sha256=prior["model_file_sha256"],
            runtime=prior["runtime"],
            package_dir=str(package_dir),
            generator_allow_connection_refused=True,
            context_budget_max=max(b["bound"] for b in budgets),
            decoder="native-choice-argmax-ties-unclear-v1",
            sampling="Every existing context, sorted by context_id; no label-based filtering",
            gate="Diagnostic only; no promotion, threshold tuning, score/count/reference changes",
            inputs={
                str(p.relative_to(staged)): _sha256(p) for p in staged.rglob("*") if p.is_file()
            },
            implementation={str(p): _sha256(p) for p in code},
        )
        if named:
            protocol.update(
                baseline_run=str(baseline_dir),
                baseline_revision=baseline_revision,
                aggregation="any-incompatible-else-all-compatible-else-unclear",
            )
        (staged / "protocol.json").write_text(
            json.dumps(protocol, indent=2, ensure_ascii=False) + "\n"
        )
        staged.rename(output_dir)
    return protocol


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["prior", "package", "output"]:
        parser.add_argument(name, type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--axes", action="store_true")
    modes.add_argument("--observed-pos", action="store_true")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--baseline-revision")
    args = parser.parse_args()
    result = prepare(
        args.prior,
        args.package,
        args.output,
        axes=args.axes,
        observed=args.observed_pos,
        baseline_dir=args.baseline,
        baseline_revision=args.baseline_revision,
    )
    print(
        "Frozen requests:", result["max_requests"], "context bound:", result["context_budget_max"]
    )
