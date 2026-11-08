"""Freeze the 144-call unit/monotonicity diagnostic without reading human labels."""

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from classificator.evaluation.dataset import _sha256, _vocabulary, _write_csv
from classificator.evaluation.d1_usage import usage_inputs
from classificator.evaluation.d1_numeric import (
    PROFILES,
    REPRESENTATIONS,
    numeric_inputs,
    select_numeric_sample,
)

EXTRA_INSTRUCTIONS = (
    " În usage, frequency este rata per token; occurrences_per_million este aceeași rată "
    "exprimată per 1.000.000 de tokeni. Dacă scenario.kind este hypothetical, evaluează "
    "datele ipotetice furnizate; nu le considera măsurători ale corpusurilor reale. "
    "În acel scenariu, presupunerile declarate despre grafie/POS/sens și calitatea "
    "utilizărilor se aplică tuturor surselor sintetice și prevalează asupra limitelor "
    "corpusurilor reale. Nu sunt furnizate scoruri sau exemple de calibrare."
)


def prepare(prior_dir, package_dir, output_dir):
    prior_dir, package_dir, output_dir = map(
        lambda p: Path(p).resolve(), [prior_dir, package_dir, output_dir]
    )
    if output_dir.exists():
        raise FileExistsError(output_dir)
    prior = json.loads((prior_dir / "protocol.json").read_text())
    if prior["kind"] != "usage-v1":
        raise ValueError("Need frozen previous usage experiment")
    for name, digest in prior["inputs"].items():
        if _sha256(prior_dir / name) != digest:
            raise ValueError("Historical input changed")
    protected = json.loads((prior_dir / "protected-inputs.json").read_text())
    for name, digest in protected.items():
        if _sha256(Path(name)) != digest:
            raise ValueError("Protected source changed")
    base = json.loads((prior_dir / "questions/B.json").read_text())
    question = dict(base, instructions=base["instructions"] + EXTRA_INSTRUCTIONS)
    pool = {}
    original = {}
    for cohort in ["150", "50"]:
        vocabulary = prior_dir / "inputs" / cohort / "vocabulary.csv"
        items, evidence = usage_inputs(vocabulary, package_dir, "B")
        pool.update({i.word_id: dict(word_id=i.word_id, word=i.word, type=i.type) for i in items})
        original.update(evidence)
    arms = [f"{p}_{r}" for p in PROFILES for r in REPRESENTATIONS]
    arms.sort(key=lambda a: hashlib.sha256(("d1-numeric-order-v1:" + a).encode()).hexdigest())
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output_dir.parent, prefix=".prepare-numeric-") as temp:
        staged = Path(temp) / "run"
        staged.mkdir()
        sample = select_numeric_sample(package_dir / "evidence.csv", staged / "sample.csv")
        folder = staged / "inputs/sample"
        folder.mkdir(parents=True)
        vocab = folder / "vocabulary.csv"
        _write_csv(vocab, ["word_id", "word", "type"], [pool[int(r["word_id"])] for r in sample])
        (staged / "questions").mkdir()
        for arm in arms:
            (staged / "questions" / f"{arm}.json").write_text(
                json.dumps(question, ensure_ascii=False, indent=2) + "\n"
            )
        projections = {arm: numeric_inputs(vocab, package_dir, arm)[1] for arm in arms}
        budget = []
        extra_question = len(json.dumps(EXTRA_INSTRUCTIONS, ensure_ascii=True).encode())
        for row in sample:
            wid = int(row["word_id"])
            receipt = prior_dir / "campaigns" / row["cohort"] / "B/records" / f"{wid}.json"
            saved = json.loads(receipt.read_text())
            state = saved["request"]["state"]
            if (
                state["word"] != row["word"]
                or state["inventory_type"] != pool[wid]["type"]
                or state["evidence"] != original[wid]
                or saved["request"]["questions"]["rarity"] != base
            ):
                raise ValueError("Historical request differs from matched evidence")
            tokens = json.loads(saved["response"])["usage"]["input_tokens"]
            if type(tokens) is not int or tokens <= 0:
                raise ValueError("Invalid historical token count")
            protected[str(receipt)] = _sha256(receipt)
            for arm in arms:
                extra_usage = len(
                    json.dumps(projections[arm][wid]["usage"], ensure_ascii=True).encode()
                )
                bound = tokens + extra_question + extra_usage + 2048
                if bound >= prior["runtime"]["context_length"]:
                    raise ValueError("Context budget exceeded; no truncation")
                budget.append(
                    dict(
                        word_id=wid,
                        arm=arm,
                        historical_input_tokens=tokens,
                        added_usage_ascii_bytes=extra_usage,
                        added_question_ascii_bytes=extra_question,
                        reserve=2048,
                        conservative_token_bound=bound,
                        receipt_sha256=_sha256(receipt),
                    )
                )
        protected[str(prior_dir / "protocol.json")] = _sha256(prior_dir / "protocol.json")
        (staged / "context-budget.json").write_text(json.dumps(budget, indent=2) + "\n")
        (staged / "protected-inputs.json").write_text(json.dumps(protected, indent=2) + "\n")
        implementation = {
            str(p.resolve()): _sha256(p)
            for p in sorted(
                Path(__file__).resolve().parents[1].joinpath("src/classificator").rglob("*.py")
            )
        }
        for name in ["prepare_d1_numeric.py", "run_d1_score_experiment.py"]:
            p = Path(__file__).with_name(name).resolve()
            implementation[str(p)] = _sha256(p)
        protocol = dict(
            schema=1,
            kind="numeric-v1",
            schedule=[["sample", a] for a in arms],
            max_requests=len(sample) * len(arms),
            model=prior["model"],
            model_file=prior["model_file"],
            model_file_sha256=prior["model_file_sha256"],
            runtime=prior["runtime"],
            package_dir=str(package_dir),
            package_manifest_sha256=_sha256(package_dir / "manifest.json"),
            generator_allow_connection_refused=True,
            sampling="Per cohort: min/lower-median/max positive wordfreq; first3 censored by SHA256(d1-numeric-v1:+ID); no labels",
            decoder="lower-median-strict-survival-gt-0.5-v1",
            context_budget_max=max(r["conservative_token_bound"] for r in budget),
            tolerances=dict(numerical=1e-6, material_cdf=0.01, endpoint_mean_responsiveness=0.1),
            gate="ppm: no adjacent median reversals or material CDF violations; responsive endpoints>=half forms per axis; material violations<=raw on both axes; no automatic promotion",
            inputs={
                str(p.relative_to(staged)): _sha256(p) for p in staged.rglob("*") if p.is_file()
            },
            implementation=implementation,
            limitations=[
                "Hypothetical counts are not corpus observations or accuracy labels",
                "12 label-blind forms, exploratory behavior only",
                "Lexical gaps remain fixed in all profiles; no imputed senses",
            ],
        )
        (staged / "protocol.json").write_text(
            json.dumps(protocol, ensure_ascii=False, indent=2) + "\n"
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
