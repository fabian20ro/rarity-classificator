"""Freeze all audited witnesses for a sequential, label-free semantic Choice pilot."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from classificator.evaluation.dataset import _sha256, _vocabulary, _write_csv
from classificator.evaluation.d1_compatibility import (
    QUESTION,
    compatibility_inputs,
    _input_hashes,
    _check_hashes,
)


def prepare(prior_dir, package_dir, output_dir):
    prior_dir, package_dir, output_dir = map(
        lambda p: Path(p).resolve(), (prior_dir, package_dir, output_dir)
    )
    if output_dir.exists():
        raise FileExistsError(output_dir)
    protected = json.loads((prior_dir / "protected-inputs.json").read_text())
    prior_path = prior_dir / "protocol.json"
    protected[str(prior_path)] = _sha256(prior_path)
    prior = json.loads(prior_path.read_text())
    if prior["kind"] != "usage-v1":
        raise ValueError("Require matched lexical usage experiment")
    protected.update({str(prior_dir / k): v for k, v in prior["inputs"].items()})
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
        budgets = []
        question_bytes = len(json.dumps(QUESTION, ensure_ascii=True).encode())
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
        (staged / "questions/semantic.json").write_text(
            json.dumps(QUESTION, ensure_ascii=False, indent=2) + "\n"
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
            kind="compatibility-v1",
            schedule=[["all", "semantic"]],
            max_requests=len(rows),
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
        (staged / "protocol.json").write_text(
            json.dumps(protocol, indent=2, ensure_ascii=False) + "\n"
        )
        staged.rename(output_dir)
    return protocol


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["prior", "package", "output"]:
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    result = prepare(args.prior, args.package, args.output)
    print(
        "Frozen requests:", result["max_requests"], "context bound:", result["context_budget_max"]
    )
