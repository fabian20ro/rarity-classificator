import pytest
from tests.test_d1_temperature import write, read
from classificator.evaluation.ambiguity import spelling_counts


def test_only_dropped_romanian_marks_count_once_per_spelling(tmp_path):
    path = tmp_path / "forms.csv"
    write(
        path,
        [dict(word_id=i, word=w) for i, w in enumerate(["ata", "ață", "in", "sări", "tară"], 1)],
    )
    counts = spelling_counts(
        path, ["aţă", "ață", "ata", "in", "șari", "țară", "țâră"], ["în", "ín", "ață"]
    )
    assert counts == {"1": (1, 1), "2": (0, 0), "3": (0, 1), "4": (0, 0), "5": (2, 0)}


def inputs(root):
    paths = [root / name for name in ("scores.csv", "alternatives.csv", "pos.csv", "pairs.csv")]
    write(
        paths[0],
        [dict(word_id=1, word="ata", cohort="150", wordfreq=0.001, baseline=3, human_level=5)],
    )
    write(paths[1], [dict(word_id=1, word="ata", inventory=1, wordfreq=0)])
    c = dict(
        word_id=1,
        word="ata",
        cohort="150",
        category_compatibility="incompatible",
        sense_prediction="unclear",
        reference="compatible",
    )
    write(paths[2], [dict(c, context_id=i) for i in ("x", "y")])
    write(
        paths[3], [dict(c, context_id="x", pair_calls=0, d1_sense="unclear", luna_sense="unclear")]
    )
    return paths


def test_screen_counts_two_conflicts_and_excludes_zero_call_pairs(tmp_path):
    from classificator.evaluation.ambiguity import screen

    rows, report = screen(*inputs(tmp_path))
    assert rows[0]["pos"] == rows[0]["narrow"] == 1
    assert rows[0]["pair_contexts"] == rows[0]["sense"] == 0
    assert report["150"]["union"]["detected"] == 1
    assert report["150"]["wordfreq_alt"]["detected"] == 0


@pytest.mark.parametrize(
    "index,key,value",
    [
        (1, "word", "ață"),
        (1, "inventory", -1),
        (2, "category_compatibility", "bad"),
        (2, "context_id", "y"),
        (3, "context_id", "z"),
        (3, "word_id", 2),
        (3, "pair_calls", -1),
    ],
)
def test_bad_inputs_abort(tmp_path, index, key, value):
    from classificator.evaluation.ambiguity import screen

    paths = inputs(tmp_path)
    rows = read(paths[index])
    rows[0][key] = value
    write(paths[index], rows)
    with pytest.raises(ValueError):
        screen(*paths)


@pytest.mark.parametrize("level,bucket", [(3, "within_one"), (1, "overestimated"), (5, "detected")])
def test_flags_ignore_labels_and_measure_harm_separately(tmp_path, level, bucket):
    from classificator.evaluation.ambiguity import screen

    paths = inputs(tmp_path)
    write(paths[0], [dict(read(paths[0])[0], human_level=level)])
    write(paths[2], [dict(read(paths[2])[0], reference="incompatible")])
    rows, report = screen(*paths)
    assert rows[0]["pos"] == 0 and rows[0]["narrow"] == 1
    assert report["150"]["union"][bucket] == 1


def test_report_splits_flags_at_tolerance_boundaries(tmp_path):
    from classificator.evaluation.ambiguity import screen

    paths = inputs(tmp_path)
    write(paths[0], [dict(read(paths[0])[0], human_level=2)])
    _, report = screen(*paths)
    assert report["150"]["union"]["delta_plus_one"] == 1
    assert report["150"]["union"]["delta_minus_two"] == 0
