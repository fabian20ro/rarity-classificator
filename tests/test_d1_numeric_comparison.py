import hashlib
import json

from scripts.compare_d1_numeric import compare
from classificator.evaluation.d1_numeric import collect_d1_numeric_csv
from tests.test_d1_usage import fixture, session
from tests.test_d1_score_mode import QUESTION, native
from tests.test_d1_scorer import models, response
from tests.test_exact_form import write_csv


def test_receipts_and_predictions_join_without_human_reference_input(tmp_path):
    vocab, pack = fixture(tmp_path)
    run = tmp_path / "run"
    (run / "inputs/sample").mkdir(parents=True)
    (run / "questions").mkdir()
    target = run / "inputs/sample/vocabulary.csv"
    target.write_bytes(vocab.read_bytes())
    write_csv(
        run / "sample.csv",
        [
            dict(word_id=1, word="ata", cohort="150", stratum="censored"),
            dict(word_id=2, word="ață", cohort="50", stratum="observed"),
        ],
    )
    arms = [
        p + "_" + r
        for p in [
            "observed",
            "frequency_low",
            "mid",
            "frequency_high",
            "dispersion_low",
            "dispersion_high",
        ]
        for r in ["raw", "ppm"]
    ]
    (run / "protected-inputs.json").write_text("{}")
    (run / "context-budget.json").write_text(
        json.dumps(
            [
                dict(word_id=wid, arm=arm, conservative_token_bound=1000)
                for wid in [1, 2]
                for arm in arms
            ]
        )
    )
    for arm in arms:
        (run / "questions" / f"{arm}.json").write_text(json.dumps(QUESTION))
    inputs = {
        str(p.relative_to(run)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in run.rglob("*")
        if p.is_file()
    }
    (run / "protocol.json").write_text(
        json.dumps(
            dict(
                kind="numeric-v1",
                inputs=inputs,
                implementation={},
                schedule=[["sample", a] for a in arms],
                max_requests=24,
                package_dir=str(pack),
                runtime=dict(context_length=16384),
                context_budget_max=1000,
            )
        )
    )
    (run / "load.json").write_text(
        json.dumps(dict(instance_id=models()["models"][0]["loaded_instances"][0]["id"]))
    )
    (run / "post-run.json").write_text(json.dumps(dict(models=dict(models=[]))))
    for arm in arms:
        http = session()
        http.post.return_value = response(dict(native(), usage=dict(input_tokens=100)))
        collect_d1_numeric_csv(
            target,
            pack,
            run / "campaigns/sample" / arm,
            arm=arm,
            model="d1-3b",
            question=QUESTION,
            http=http,
        )
    (run / "completed-transfers.jsonl").write_text(
        "".join(
            json.dumps(dict(start=2 * i, finish=2 * i + 1, status=200)) + "\n" for i in range(24)
        )
    )
    (run / "transfers.jsonl").write_text("{}\n" * 24)
    result = compare(run, tmp_path / "comparison")
    assert result["calls"] == 24
    assert result["axes"]["ppm"]["frequency"]["flat_pairs"] == 4
    assert (
        json.loads((tmp_path / "comparison/verification.json").read_text())["human_reference_input"]
        is False
    )
