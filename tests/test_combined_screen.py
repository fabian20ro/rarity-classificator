from classificator.evaluation.combined_screen import context_signals


def test_exact_name_span_and_punctuation():
    text = "ana pop și ana."
    assert context_signals("ana", text, [(0, 7, "PERSON")]) == (True, True, False)
    assert context_signals("ana", "banana.", [(0, 6, "PERSON")]) == (False, False, False)
    assert context_signals("ana", "ana", [(0, 3, "LOC")]) == (False, False, False)
    assert context_signals("abc", "abc (alfa beta cod)", []) == (False, False, True)


def test_case_preserved_before_exact_romanian_lookup():
    from classificator.evaluation.combined_screen import case_signals

    raw = ["Ana\t8", "ana\t2", "ANA\t1", "PAG\t8", "pag\t2", "păg\t100", "În\t50", "In\t9"]
    assert case_signals(raw, {"ana", "pag", "in", "absent"}) == {
        "ana": "capitalized",
        "pag": "acronym",
        "in": "insufficient",
        "absent": "insufficient",
    }


import pytest
from tests.test_d1_temperature import read, write


def fixture(root):
    forms = root / "forms.csv"
    contexts = root / "contexts.csv"
    write(
        forms,
        [
            dict(word_id=1, word="ana", cohort="150", remaining=1, delta=-2),
            dict(word_id=2, word="pag", cohort="unlabelled", remaining=0, delta=""),
        ],
    )
    write(
        contexts,
        [
            dict(
                word_id=i,
                word=w,
                context_id=f"{i}{j}",
                document_sha256=str(j) * 64,
                name=int(i == 1),
                period=int(j == 1),
                expansion=0,
            )
            for i, w in [(1, "ana"), (2, "pag")]
            for j in (1, 2)
        ],
    )
    return forms, contexts


def test_two_witnesses_and_no_double_increment(tmp_path):
    from classificator.evaluation.combined_screen import detect

    forms, contexts = fixture(tmp_path)
    rows = detect(forms, contexts, {"ana": "capitalized", "pag": "acronym"})
    assert rows["1"]["name"] == rows["1"]["combined"] == rows["1"]["with_case"] == 1
    assert rows["2"]["combined"] == 0 and rows["2"]["with_case"] == 1


@pytest.mark.parametrize("damage", ["missing", "word", "context_id", "document_sha256", "name"])
def test_corrupt_witnesses_abort(tmp_path, damage):
    from classificator.evaluation.combined_screen import detect

    forms, contexts = fixture(tmp_path)
    data = read(contexts)
    if damage == "missing":
        data.pop()
    else:
        data[0][damage] = {
            "word": "alt",
            "context_id": "12",
            "document_sha256": "2" * 64,
            "name": "unknown",
        }[damage]
    write(contexts, data)
    with pytest.raises(ValueError):
        detect(forms, contexts, {"ana": "capitalized", "pag": "ordinary"})


def test_paired_simulation_preserves_fallback_and_separates_unlabelled(tmp_path):
    from classificator.evaluation.combined_screen import detect, simulate

    forms, contexts = fixture(tmp_path)
    rows = detect(forms, contexts, {"ana": "capitalized", "pag": "ordinary"})
    path = tmp_path / "scores.csv"
    a = dict(
        word_id=1, word="ana", cohort="150", wordfreq=0.01, baseline=3, relaxed=3, human_level=5
    )
    write(
        path,
        [a, dict(a, word_id=3, word="test", cohort="50", wordfreq="", baseline=4, human_level=2)],
    )
    predictions, report = simulate(path, rows)
    assert [r["with_case"] for r in predictions] == [4, 3]
    assert report["150"]["combined"]["vs_baseline"]["severe_avoided"] == 1
    assert report["50"]["combined"]["vs_relaxed"]["severe_avoided"] == 0
    assert report["unlabelled"]["combined"] == 0


@pytest.mark.parametrize(
    "change",
    [
        dict(word="alt"),
        dict(cohort="50"),
        dict(wordfreq=""),
        dict(relaxed=2),
        dict(word_id=3),
        dict(human_level=6),
    ],
)
def test_wrong_grid_cannot_simulate(tmp_path, change):
    from classificator.evaluation.combined_screen import detect, simulate

    forms, contexts = fixture(tmp_path)
    rows = detect(forms, contexts, {"ana": "capitalized", "pag": "ordinary"})
    path = tmp_path / "scores.csv"
    a = dict(
        word_id=1, word="ana", cohort="150", wordfreq=0.01, baseline=3, relaxed=3, human_level=5
    )
    write(path, [a | change])
    with pytest.raises(ValueError):
        simulate(path, rows)


def test_detecting_a_three_level_gap_is_not_a_rescue(tmp_path):
    from classificator.evaluation.combined_screen import detect, simulate

    forms, contexts = fixture(tmp_path)
    rows = detect(forms, contexts, {"ana": "capitalized", "pag": "ordinary"})
    path = tmp_path / "scores.csv"
    write(
        path,
        [
            dict(
                word_id=1,
                word="ana",
                cohort="150",
                wordfreq=0.01,
                baseline=2,
                relaxed=2,
                human_level=5,
            )
        ],
    )
    _, report = simulate(path, rows)
    assert report["150"]["case"]["detected"] == 1
    assert report["150"]["case"]["vs_relaxed"]["severe_avoided"] == 0
    assert report["150"]["case"]["within_one_flags"] == 0
