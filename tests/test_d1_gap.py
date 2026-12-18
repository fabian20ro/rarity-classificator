import pytest
from tests.test_d1_temperature import write
from classificator.evaluation.d1_documents import compare_gap


def inputs(root, **changes):
    source = root / "scores.csv"
    control = root / "documents.csv"
    identity = dict(word_id=1, word="ață", cohort="150", human_level=5, baseline=4)
    write(source, [dict(identity, d1_calibrated=3, margin=-0.10) | changes])
    write(control, [dict(identity, documents=2, confirmed=4, wordfreq="")])
    return source, control


def test_relaxed_gap_at_margin_boundary_reports_introduced_severe_five(tmp_path):
    rows, report = compare_gap(*inputs(tmp_path))
    assert rows[0]["relaxed"] == 3
    assert report["150"]["vs_strict"]["true5"] == dict(severe_avoided=0, severe_introduced=1)


@pytest.mark.parametrize(
    "changes",
    [
        dict(word="ata"),
        dict(human_level=2),
        dict(cohort="50"),
        dict(margin="nan"),
        dict(d1_calibrated=2),
        dict(word_id=2),
    ],
)
def test_reject_inconsistent_control_or_score(tmp_path, changes):
    with pytest.raises(ValueError):
        compare_gap(*inputs(tmp_path, **changes))


@pytest.mark.parametrize(
    "level,margin,docs,base,strict,expected",
    [
        (3, -0.099, 2, 4, 4, 4),
        (3, -0.3, 1, 4, 4, 4),
        (3, -0.3, 2, 5, 5, 5),
        (4, -0.3, 2, 4, 4, 4),
        (2, -0.3, 2, 4, 3, 3),
        (3, -0.3, 2, 4, 4, 3),
    ],
)
def test_only_gap_changes_and_comparison_is_paired(
    tmp_path, level, margin, docs, base, strict, expected
):
    from tests.test_d1_temperature import read

    source, control = inputs(
        tmp_path, d1_calibrated=level, margin=margin, baseline=base, human_level=2
    )
    write(
        control,
        [dict(read(control)[0], documents=docs, baseline=base, confirmed=strict, human_level=2)],
    )
    rows, report = compare_gap(source, control)
    assert rows[0]["relaxed"] == expected
    assert report["150"]["vs_baseline"]["all"]["severe_avoided"] == int(expected == 3)
    assert report["150"]["vs_strict"]["all"]["severe_avoided"] == int(expected != strict)


def test_level_five_regression_fails_gate(tmp_path):
    _, report = compare_gap(*inputs(tmp_path))
    assert report["150"]["metrics"]["relaxed"]["true5"]["severe"] == 1
    assert report["150"]["metrics"]["strict"]["true5"]["severe"] == 0
    assert not report["gate"]["strict"]["passes"]
