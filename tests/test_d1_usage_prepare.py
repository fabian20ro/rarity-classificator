import json

import pytest

from scripts.prepare_d1_usage_experiment import prepare
from classificator.evaluation.d1_usage import usage_inputs
from tests.test_d1_usage import fixture
from tests.test_exact_form import write_csv
from tests.test_d1_score_mode import QUESTION


def prior_fixture(root):
    vocab, package = fixture(root)
    items, evidence = usage_inputs(vocab, package, "A")
    prior = root / "prior"
    (prior / "questions").mkdir(parents=True)
    (prior / "questions/B.json").write_text(json.dumps(QUESTION))
    (prior / "protected-inputs.json").write_text("{}")
    protocol = dict(
        inputs={},
        model="d1-3b",
        model_file="/test/weights",
        model_file_sha256="f" * 64,
        runtime=dict(context_length=16384, parallel=1),
    )
    (prior / "protocol.json").write_text(json.dumps(protocol))
    for cohort, item in zip(["150", "50"], items):
        folder = prior / "inputs" / cohort
        folder.mkdir(parents=True)
        write_csv(
            folder / "vocabulary.csv", [dict(word_id=item.word_id, word=item.word, type=item.type)]
        )
        folder = prior / "campaigns" / cohort / "B/records"
        folder.mkdir(parents=True)
        receipt = dict(
            request=dict(
                state=dict(
                    word=item.word, inventory_type=item.type, evidence=evidence[item.word_id]
                ),
                questions=dict(rarity=QUESTION),
            ),
            response=json.dumps(dict(usage=dict(input_tokens=100))),
        )
        (folder / f"{item.word_id}.json").write_text(json.dumps(receipt))
    return prior, package


def test_prepare_pins_common_questions_budget_and_sources_without_references(tmp_path):
    prior, package = prior_fixture(tmp_path)
    protocol = prepare(prior, package, tmp_path / "run")
    assert protocol["max_requests"] == 6
    assert 2148 < protocol["context_budget_max"] < 16384
    assert len({(tmp_path / "run/questions" / f"{a}.json").read_bytes() for a in "ABC"}) == 1
    assert not list((tmp_path / "run").rglob("*reference*"))
    with pytest.raises(FileExistsError):
        prepare(prior, package, tmp_path / "run")


@pytest.mark.parametrize("defect", ["context", "lexical"])
def test_prepare_rejects_unmatched_or_overbudget_historical_token_reference(tmp_path, defect):
    prior, package = prior_fixture(tmp_path)
    if defect == "context":
        p = prior / "protocol.json"
        value = json.loads(p.read_text())
        value["runtime"]["context_length"] = 100
        p.write_text(json.dumps(value))
    else:
        p = prior / "campaigns/150/B/records/1.json"
        value = json.loads(p.read_text())
        value["request"]["state"]["evidence"]["valid_pos"] = ["verb"]
        p.write_text(json.dumps(value))
    with pytest.raises(ValueError):
        prepare(prior, package, tmp_path / "run")
    assert not (tmp_path / "run").exists()
