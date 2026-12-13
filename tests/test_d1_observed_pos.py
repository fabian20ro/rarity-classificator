import json
import pytest

from classificator.evaluation.d1_compatibility import collect_compatibility_csv
from tests.test_d1_usage import fixture, session
from tests.test_d1_scorer import response


def native_pos(label="noun"):
    from classificator.evaluation.d1_observed_pos import QUESTION

    return dict(
        answers=dict(
            compatibility=dict(
                type="choice",
                choice=label,
                probabilities={k: 1.0 if k == label else 0.0 for k in QUESTION["criteria"]},
            )
        ),
        usage=dict(input_tokens=120),
    )


def test_observed_pos_csv_receives_only_word_and_context(tmp_path):
    vocab, pack = fixture(tmp_path)
    http = session()
    http.post.return_value = response(native_pos())
    rows = collect_compatibility_csv(
        vocab, pack, tmp_path / "out", model="d1-3b", http=http, variant="observed_pos"
    )
    sent = http.post.call_args.kwargs["json"]
    assert sent["state"] == dict(word="ață", context="Fir de ață albă.")
    assert rows[0]["prediction"] == "noun"
    assert rows[0]["p_noun"] == 1
    assert all(k not in json.dumps(sent) for k in ["valid_pos", "observed_pos", "review_decision"])
    http.reset_mock()
    collect_compatibility_csv(
        vocab, pack, tmp_path / "out", model="d1-3b", http=http, variant="observed_pos"
    )
    http.post.assert_not_called()


def test_pos_csv_report_matches_category_but_preserves_unverified_morphology(tmp_path):
    from classificator.evaluation.d1_observed_pos import compare_observed_pos_csv
    from tests.test_d1_compatibility import native

    vocab, pack = fixture(tmp_path)
    http = session()
    http.post.return_value = response(native())
    joint = tmp_path / "joint"
    collect_compatibility_csv(vocab, pack, joint, model="d1-3b", http=http)
    axes = {}
    for axis in ["spelling", "pos", "sense"]:
        axes[axis] = tmp_path / axis
        n = native()
        n["answers"]["compatibility"].update(
            choice="compatible", probabilities=dict(compatible=1, incompatible=0, unclear=0)
        )
        http.post.return_value = response(n)
        collect_compatibility_csv(vocab, pack, axes[axis], model="d1-3b", http=http, variant=axis)
    http.post.return_value = response(native_pos())
    observed = tmp_path / "observed"
    collect_compatibility_csv(
        vocab, pack, observed, model="d1-3b", http=http, variant="observed_pos"
    )
    report = compare_observed_pos_csv(
        vocab, pack, observed, vocab, axes, vocab, joint, tmp_path / "report"
    )
    assert report["all"]["new_candidate"]["confusion"]["compatible"]["compatible"] == 1
    from tests.test_usage_evidence import read

    row = read(tmp_path / "report/comparison.csv")[0]
    assert row["observed_pos"] == "noun"
    assert row["category_compatibility"] == "compatible"
    assert row["morphology_status"] == "not_inferred"
    assert json.loads(row["allowed_pos_json"]) == ["substantiv feminin"]
    assert report["pos_reference"]["available"] == 1
    assert report["pos_reference"]["unambiguous_matches"] == 1


@pytest.mark.parametrize(
    "labels, observed, expected",
    [
        (["substantiv feminin plural"], "noun", "compatible"),
        (["substantiv neutru · plural: cartere"], "noun", "compatible"),
        (["adjectiv · feminin: pagă"], "adjective", "compatible"),
        (["substantiv masculin / neutru · construcții"], "noun", "compatible"),
        (["substantiv în locuțiuni adverbiale"], "adverb", "incompatible"),
        (["verb tranzitiv"], "noun", "incompatible"),
        (["verb tranzitiv"], "supine", "unclear"),
        (["verb tranzitiv"], "infinitive", "compatible"),
        (["participiu verbal"], "adjective", "incompatible"),
        (["adjectiv pronominal"], "pronominal_adjective", "compatible"),
        (["substantiv neutru / participiu verbal"], "supine", "unclear"),
        (["categorie necunoscută"], "noun", "unclear"),
        (["neutru"], "noun", "unclear"),
        (["substantiv", "categorie necunoscută"], "adverb", "unclear"),
        (["substantiv"], "proper_noun", "incompatible"),
        (["substantiv"], "unclear", "unclear"),
    ],
)
def test_pos_csv_normalizes_conservatively_and_retains_source(tmp_path, labels, observed, expected):
    from classificator.evaluation.d1_observed_pos import classify_pos_csv
    from tests.test_exact_form import write_csv

    evidence = dict(
        coverage="source_bounded_not_exhaustive",
        valid_pos=labels,
        senses=[
            dict(
                pos=labels[0],
                definition="Sens local.",
                number_restriction="singular",
                grammar=["plural", "singular"],
                context=[],
                context_incomplete=False,
            )
        ],
    )
    lex = tmp_path / "lex.csv"
    pred = tmp_path / "pred.csv"
    write_csv(lex, [dict(word_id=1, word="formă", evidence_json=json.dumps(evidence))])
    write_csv(pred, [dict(context_id="test", word_id=1, word="formă", prediction=observed)])
    row = classify_pos_csv(pred, lex, tmp_path / "out.csv")[0]
    assert row["category_compatibility"] == expected
    assert json.loads(row["allowed_pos_json"]) == labels
    assert json.loads(row["restrictions_json"])[0]["number_restriction"] == "singular"
    assert json.loads(row["restrictions_json"])[0]["grammar"] == ["plural", "singular"]
    assert row["morphology_status"] == "not_inferred"


def test_pos_tie_abstains_and_foreign_label_fails_without_retry(tmp_path):
    vocab, pack = fixture(tmp_path)
    http = session()
    payload = native_pos()
    payload["answers"]["compatibility"]["probabilities"].update(noun=0.5, adjective=0.5)
    http.post.return_value = response(payload)
    result = collect_compatibility_csv(
        vocab, pack, tmp_path / "tie", model="d1-3b", http=http, variant="observed_pos"
    )
    assert result[0]["prediction"] == "unclear"
    payload["answers"]["compatibility"]["probabilities"]["invented"] = 0
    http.post.return_value = response(payload)
    with pytest.raises(RuntimeError, match="failed"):
        collect_compatibility_csv(
            vocab, pack, tmp_path / "bad", model="d1-3b", http=http, variant="observed_pos"
        )
    http.reset_mock()
    with pytest.raises(RuntimeError, match="checkpoint"):
        collect_compatibility_csv(
            vocab, pack, tmp_path / "bad", model="d1-3b", http=http, variant="observed_pos"
        )
    http.post.assert_not_called()
