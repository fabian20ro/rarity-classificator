import json

from classificator.evaluation.d1_compatibility import collect_compatibility_csv
from tests.test_d1_usage import fixture, session
from tests.test_d1_compatibility import native
from tests.test_d1_scorer import response


def test_axes_keep_identical_evidence_and_one_question_per_request(tmp_path):
    vocab, pack = fixture(tmp_path)
    states, instructions = [], []
    for variant in ["spelling", "pos", "sense"]:
        http = session()
        http.post.return_value = response(native())
        rows = collect_compatibility_csv(
            vocab, pack, tmp_path / variant, model="d1-3b", http=http, variant=variant
        )
        assert rows[0]["prediction"] == "unclear"
        assert http.post.call_count == 1
        payload = http.post.call_args.kwargs["json"]
        assert set(payload["questions"]) == {"compatibility"}
        states.append(payload["state"])
        instructions.append(payload["questions"]["compatibility"]["instructions"])
        assert "observed_pos" not in json.dumps(payload)
    assert states[0] == states[1] == states[2]
    assert len(set(instructions)) == 3
    assert "grafia" in instructions[0]
    assert "parte de vorbire" in instructions[1]
    assert "sens" in instructions[2]


def test_csv_comparison_recovers_eligible_without_inventing_joint_probability(tmp_path):
    from classificator.evaluation.d1_context_axes import compare_context_axes_csv

    vocab, pack = fixture(tmp_path)
    baseline = tmp_path / "joint"
    http = session()
    http.post.return_value = response(native())
    collect_compatibility_csv(vocab, pack, baseline, model="d1-3b", http=http)
    campaigns = {}
    for axis in ["spelling", "pos", "sense"]:
        campaigns[axis] = tmp_path / axis
        answer = native()
        answer["answers"]["compatibility"].update(
            choice="compatible", probabilities=dict(compatible=0.8, incompatible=0.1, unclear=0.1)
        )
        http.post.return_value = response(answer)
        collect_compatibility_csv(
            vocab, pack, campaigns[axis], model="d1-3b", http=http, variant=axis
        )
    report = compare_context_axes_csv(vocab, pack, campaigns, vocab, baseline, tmp_path / "report")
    assert report["all"]["axes"]["confusion"]["compatible"]["compatible"] == 1
    assert report["all"]["paired"]["eligible_acceptances_gained"] == 1
    assert report["all"]["paired"]["rejected_acceptances_added"] == 0
    from tests.test_usage_evidence import read

    row = read(tmp_path / "report/comparison.csv")[0]
    assert row["prediction"] == "compatible"
    assert row["baseline_prediction"] == "unclear"
    assert "p_compatible" not in row
    assert float(row["sense_p_compatible"]) == 0.8


import pytest


@pytest.mark.parametrize(
    "decisions, expected",
    [
        (("compatible", "compatible", "compatible"), "compatible"),
        (("unclear", "compatible", "compatible"), "unclear"),
        (("compatible", "unclear", "compatible"), "unclear"),
        (("compatible", "compatible", "unclear"), "unclear"),
        (("incompatible", "unclear", "unclear"), "incompatible"),
        (("unclear", "incompatible", "unclear"), "incompatible"),
        (("unclear", "unclear", "incompatible"), "incompatible"),
        (("unclear", "unclear", "unclear"), "unclear"),
    ],
)
def test_csv_aggregation_respects_each_axis_and_uncertainty(tmp_path, decisions, expected):
    from classificator.evaluation.d1_context_axes import compare_context_axes_csv

    vocab, pack = fixture(tmp_path)
    http = session()
    http.post.return_value = response(native())
    baseline = tmp_path / "baseline"
    collect_compatibility_csv(vocab, pack, baseline, model="d1-3b", http=http)
    campaigns = {}
    for axis, label in zip(["spelling", "pos", "sense"], decisions):
        answer = native()
        answer["answers"]["compatibility"].update(
            choice=label,
            probabilities={
                k: 0.8 if k == label else 0.1 for k in ["compatible", "incompatible", "unclear"]
            },
        )
        http.post.return_value = response(answer)
        campaigns[axis] = tmp_path / axis
        collect_compatibility_csv(
            vocab, pack, campaigns[axis], model="d1-3b", http=http, variant=axis
        )
    result = compare_context_axes_csv(
        vocab, pack, campaigns, vocab, baseline, tmp_path / "comparison"
    )
    assert result["all"]["axes"]["confusion"]["compatible"][expected] == 1


def test_axes_resume_is_idempotent_and_cannot_switch_question(tmp_path):
    vocab, pack = fixture(tmp_path)
    http = session()
    http.post.return_value = response(native())
    out = tmp_path / "spelling"
    collect_compatibility_csv(vocab, pack, out, model="d1-3b", http=http, variant="spelling")
    http.reset_mock()
    collect_compatibility_csv(vocab, pack, out, model="d1-3b", http=http, variant="spelling")
    http.post.assert_not_called()
    with pytest.raises(ValueError, match="changed"):
        collect_compatibility_csv(vocab, pack, out, model="d1-3b", http=http, variant="pos")
    http.post.assert_not_called()
