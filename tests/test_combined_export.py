import pytest
from tests.test_d1_temperature import read, write
from classificator.evaluation.combined_export import simulate_export


def fixture(root):
    paths = [root / name for name in ("scores.csv", "features.csv", "flags.csv", "controls.csv")]
    row = dict(
        word_id=1,
        word="test",
        cohort="reviewed",
        baseline=4,
        wordfreq="",
        retained=2,
        documents=2,
        d1_calibrated=3,
    )
    write(
        paths[0],
        [row, dict(row, word_id=2, word="in", cohort="unlabelled", wordfreq=0.001, baseline=1)],
    )
    write(
        paths[1],
        [
            {k: r[k] for k in ("word_id", "word", "wordfreq", "retained", "documents")}
            | dict(q2=0.5, q3=0.375)
            for r in read(paths[0])
        ],
    )
    write(
        paths[2],
        [dict(word_id=2, word="in", cohort="unlabelled", remaining=1, status="no_candidate")],
    )
    write(
        paths[3], [dict(word_id=1, word="test", cohort="50", human_level=5, baseline=4, spelling=3)]
    )
    return paths


def test_human_priority_is_a_separate_output(tmp_path):
    a, b = simulate_export(*fixture(tmp_path))
    assert (a["automatic"], a["final"], a["final_source"]) == (3, 5, "human")
    assert a["automatic_delta"] == -1 and a["final_delta"] == 1
    assert (b["automatic"], b["final"], b["final_source"]) == (2, 2, "spelling_pos")
    assert b["human_level"] == ""


@pytest.mark.parametrize(
    "index,key,value",
    [
        (0, "word", "alt"),
        (0, "cohort", "unlabelled"),
        (1, "documents", "1"),
        (1, "q2", "nan"),
        (2, "word_id", 1),
        (2, "remaining", "2"),
        (3, "word_id", 2),
        (3, "human_level", 0),
        (3, "spelling", 4),
    ],
)
def test_bad_provenance_or_changed_control_fails(tmp_path, index, key, value):
    paths = fixture(tmp_path)
    data = read(paths[index])
    data[0][key] = value
    write(paths[index], data)
    with pytest.raises(ValueError):
        simulate_export(*paths)


@pytest.mark.parametrize(
    "retained,docs,expected",
    [(0, 0, "no_context"), (1, 1, "single_context"), (2, 1, "no_matching_pair")],
)
def test_record_why_the_fallback_stays(tmp_path, retained, docs, expected):
    paths = fixture(tmp_path)
    for path in paths[:2]:
        data = read(path)
        data[0].update(retained=retained, documents=docs)
        write(path, data)
    write(paths[3], [dict(read(paths[3])[0], spelling=4)])
    row = simulate_export(*paths)[0]
    assert row["automatic"] == 4 and row["evidence_gap"] == expected


def test_inventory_counts_distinct_forms_and_excludes_all_human_rows(tmp_path):
    from classificator.evaluation.combined_export import inventory_scope

    inventory = tmp_path / "inventory.csv"
    fineweb = tmp_path / "counts.csv"
    row = dict(word_id=1, word="test", baseline_level=4, decision_source="baseline")
    rows = [
        row,
        dict(row, word_id=2),
        dict(row, word_id=3, word="in", decision_source="human"),
        dict(row, word_id=4, word="gol"),
    ]
    write(inventory, rows)
    write(
        fineweb,
        [
            dict(word_id=r["word_id"], word=r["word"], document_count=0 if i == 3 else 3)
            for i, r in enumerate(rows)
        ],
    )
    report = inventory_scope(inventory, fineweb, {"test"})
    assert report["forms"] == 3 and report["human"] == 1
    assert report["fallback_two_documents"] == 1 and report["outside_sample"] == 0
