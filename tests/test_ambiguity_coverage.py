import pytest
from tests.test_d1_temperature import read, write
from classificator.evaluation.ambiguity import coverage_screen


def inputs(root):
    source = root / "coverage.csv"
    evidence = root / "evidence.csv"
    row = dict(
        word_id=1,
        word="ata",
        cohort="reviewed",
        baseline=3,
        wordfreq=0.001,
        retained=2,
        d1_calibrated=2,
    )
    write(
        source,
        [
            row,
            dict(row, word_id=2, word="in", cohort="unlabelled"),
            dict(row, word_id=3, word="gol", wordfreq="", baseline=4),
        ],
    )
    item = dict(
        word_id=1,
        word="ata",
        inventory=1,
        wordfreq_alt=0,
        pos_conflicts=1,
        pos_unclear=0,
        definite_noun_conflicts=0,
        gpt=5,
        qwen="",
        human=5,
    )
    write(evidence, [item, dict(item, word_id=2, word="in", inventory=0, wordfreq_alt=1, human="")])
    return source, evidence


def test_separate_controls_and_avoid_treating_judges_as_labels(tmp_path):
    rows, report = coverage_screen(*inputs(tmp_path))
    assert [r["flag"] for r in rows] == [1, 1]
    assert report["reviewed"]["severe"] == 1
    assert "severe" not in report["unlabelled"]
    assert report["unlabelled"]["flagged"] == 1


@pytest.mark.parametrize(
    "key,value",
    [
        ("word", "în"),
        ("human", "3"),
        ("pos_unclear", "2"),
        ("inventory", "-1"),
        ("word_id", "4"),
        ("gpt", "0"),
        ("qwen", "6"),
    ],
)
def test_bad_provenance_or_coverage_is_rejected(tmp_path, key, value):
    a, b = inputs(tmp_path)
    data = read(b)
    data[1][key] = value
    write(b, data)
    with pytest.raises(ValueError):
        coverage_screen(a, b)


@pytest.mark.parametrize(
    "spelling,pos,unclear,expected", [(1, 0, 2, 0), (0, 2, 0, 0), (1, 1, 1, 1)]
)
def test_require_both_signals_and_compare_available_judges(
    tmp_path, spelling, pos, unclear, expected
):
    a, b = inputs(tmp_path)
    data = read(b)
    data[1].update(wordfreq_alt=spelling, pos_conflicts=pos, pos_unclear=unclear)
    write(b, data)
    rows, report = coverage_screen(a, b)
    assert rows[1]["flag"] == expected
    group = report["unlabelled"]["flagged_judges"]
    assert group["gpt"]["closer"] == expected
    assert group["d1_calibrated"]["farther"] == expected
    assert group["qwen"]["available"] == 0
    assert report["reviewed"]["severe_after"] == 0


def test_definite_noun_morphology_is_diagnostic_only(tmp_path):
    a, b = inputs(tmp_path)
    data = read(b)
    data[1].update(pos_conflicts=2, definite_noun_conflicts=2)
    data[0].update(definite_noun_conflicts=0)
    write(b, data)
    rows, report = coverage_screen(a, b)
    assert rows[1]["flag"] == 1
    assert report["unlabelled"]["flagged_two_definite_nouns"] == 1
