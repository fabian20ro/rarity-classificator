import pytest
from tests.test_d1_temperature import write, read
from classificator.evaluation.d1_residual import audit_residual


def inputs(root):
    scores = root / "scores.csv"
    pos = root / "pos.csv"
    r = dict(
        word_id=1, word="ata", cohort="150", wordfreq=".001", human_level=5, baseline=3, relaxed=3
    )
    write(
        scores,
        [
            r,
            dict(r, word_id=2, word="ață", human_level=2),
            dict(r, word_id=3, word="test", baseline=4, relaxed=4, human_level=2),
        ],
    )
    c = dict(
        context_id="x",
        word_id=1,
        word="ata",
        cohort="150",
        category_compatibility="compatible",
        reference="incompatible",
        observed_pos="noun",
    )
    write(
        pos,
        [
            c,
            dict(
                c, context_id="y", observed_pos="finite_verb", category_compatibility="incompatible"
            ),
        ],
    )
    return scores, pos


def test_rejected_context_can_still_pass_pos_and_is_not_sense_support(tmp_path):
    rows, report = audit_residual(*inputs(tmp_path))
    assert [r["word"] for r in rows] == ["ata"]
    assert rows[0]["status"] == "all_rejected"
    assert rows[0]["pos_compatible_rejected"] == 1
    assert report["150"]["underestimated"] == 1
    assert report["150"]["true5"] == 1


@pytest.mark.parametrize(
    "damage", ["duplicate", "identity", "cohort", "reference", "pos", "unknown_id", "changed_score"]
)
def test_corrupt_binding_or_reference_fails(tmp_path, damage):
    scores, pos = inputs(tmp_path)
    rows = read(pos)
    if damage == "changed_score":
        data = read(scores)
        data[0]["relaxed"] = "2"
        write(scores, data)
    else:
        key, value = {
            "duplicate": ("context_id", "y"),
            "identity": ("word", "ață"),
            "cohort": ("cohort", "50"),
            "reference": ("reference", ""),
            "pos": ("category_compatibility", "bad"),
            "unknown_id": ("word_id", "99"),
        }[damage]
        rows[0][key] = value
        write(pos, rows)
    with pytest.raises(ValueError):
        audit_residual(scores, pos)


@pytest.mark.parametrize(
    "refs,expected",
    [
        ([], "no_context"),
        (["unclear", "incompatible"], "unresolved"),
        (["compatible", "compatible"], "supported"),
        (["compatible", "incompatible"], "mixed"),
    ],
)
def test_separate_uncertainty_from_rejection_and_count_overestimates(tmp_path, refs, expected):
    scores, pos = inputs(tmp_path)
    write(scores, [dict(read(scores)[0], human_level=1)])
    data = read(pos)
    if refs:
        write(pos, [dict(r, reference=v) for r, v in zip(data, refs)])
    else:
        pos.write_text(pos.read_text().splitlines()[0] + "\n")
    rows, report = audit_residual(scores, pos)
    assert rows[0]["status"] == expected
    assert report["150"]["overestimated"] == 1


def test_rejection_screen_counts_in_tolerance_controls_and_requires_two_contexts(tmp_path):
    scores, pos = inputs(tmp_path)
    data = read(pos)
    extra = [dict(r, word_id=2, word="ață", context_id="extra" + r["context_id"]) for r in data]
    write(pos, data + extra)
    rows, report = audit_residual(scores, pos)
    assert len(rows) == 1
    assert report["150"]["both_rejected"] == dict(underestimated=1, within_one=1, overestimated=0)
    write(pos, data + extra[:1])
    assert audit_residual(scores, pos)[1]["150"]["both_rejected"]["within_one"] == 0
