import pytest
from tests.test_d1_temperature import write
from classificator.evaluation.d1_coverage import coverage


def test_separate_reviewed_from_unlabelled_without_assuming_missing_documents_are_negative(
    tmp_path,
):
    source = tmp_path / "forms.csv"
    a = dict(
        word_id="1",
        word="ață",
        wordfreq="",
        q1=0.5,
        q2=0.2,
        q3=0.1,
        q4=0.05,
        retained=2,
        documents=2,
    )
    write(source, [a, dict(a, word_id="2", word="ata", retained=0, documents=0)])
    fit = dict(
        train_ids=["3"],
        frequency={"thresholds": [1, 2, 3, 4]},
        models={"d1_calibrated": {"intercept": 0, "coefficients": {"d1_expected": 1}}},
    )
    rows, report = coverage(source, {"1": "ață"}, fit)
    assert rows[0]["confirmed"] == 3
    assert rows[1]["confirmed"] == 4
    assert report["reviewed"]["all"]["confirmed"] == 1
    assert report["unlabelled"]["missing_wordfreq"]["signal"] == 1
    assert report["unlabelled"]["all"]["no_context"] == 1


@pytest.mark.parametrize("damage", ["train", "review", "probability", "counts", "frequency"])
def test_invalid_coverage_inputs_fail_closed(tmp_path, damage):
    source = tmp_path / "forms.csv"
    a = dict(
        word_id="1",
        word="ață",
        wordfreq="",
        q1=0.5,
        q2=0.2,
        q3=0.1,
        q4=0.05,
        retained=2,
        documents=2,
    )
    if damage == "probability":
        a["q2"] = 0.9
    if damage == "counts":
        a["retained"] = 1
    if damage == "frequency":
        a["wordfreq"] = "nan"
    write(source, [a])
    fit = dict(
        train_ids=["1" if damage == "train" else "3"],
        frequency={"thresholds": [1, 2, 3, 4]},
        models={"d1_calibrated": {"intercept": 0, "coefficients": {"d1_expected": 1}}},
    )
    with pytest.raises(ValueError):
        coverage(source, {"1": "ata" if damage == "review" else "ață"}, fit)


def test_distinguish_missing_context_from_failed_pos_and_docs_only(tmp_path):
    source = tmp_path / "forms.csv"
    a = dict(
        word_id="1",
        word="ață",
        wordfreq="",
        q1=0.5,
        q2=0.2,
        q3=0.1,
        q4=0.05,
        retained=2,
        documents=0,
    )
    write(
        source,
        [
            a,
            dict(a, word_id="2", word="ata", retained=0),
            dict(a, word_id="3", word="atât", documents=2, q1=1, q2=1, q3=1, q4=1),
        ],
    )
    fit = dict(
        train_ids=[],
        frequency=None,
        models={"d1_calibrated": {"intercept": 0, "coefficients": {"d1_expected": 1}}},
    )
    _, report = coverage(source, {}, fit)
    summary = report["unlabelled"]["all"]
    assert summary["signal_no_context"] == 1
    assert summary["signal_no_compatible_pos"] == 1
    assert summary["two_documents_without_signal"] == 1
