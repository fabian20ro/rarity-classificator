from pathlib import Path
import runpy
import pytest

simulate = runpy.run_path(
    str(
        Path(__file__).parents[1]
        / "docs/research/2026-12-22-nemotron-guarded-batch/prepare.py"
    )
)["simulate"]


def sample(i, word, old="4", new="2", review=""):
    db = dict(
        word_id=str(i), word=word, type="N", rarity_level=old, version=str(i + 10)
    )
    row = dict(
        word_id=str(i),
        word=word,
        type="N",
        previous_level=old,
        final_level=new,
        snapshot_version=db["version"],
        protected="0",
        upload_allowed="0",
        semantic_status=review,
        decision_source="nemotron_fw",
        reason="minimal_low",
    )
    return db, row


def test_hold_all_ids_and_require_receipt_for_inverse():
    db, rows = map(
        list,
        zip(
            sample(1, "a", review="risk_review"),
            sample(2, "a", review="risk_review"),
            sample(3, "b"),
        ),
    )
    result = simulate(db, rows, rows[:2], [])
    assert [r["final_level"] for r in result["inventory"]] == ["4", "4", "2"]
    (change,) = result["apply"]
    (inverse,) = result["rollback"]
    assert change["expected_version"] == "13"
    assert inverse["expected_level"] == "2" and inverse["restore_level"] == "4"
    assert inverse["version_source"] == "committed_apply_receipt_required"
    assert "expected_version" not in inverse


@pytest.mark.parametrize(
    "field,value",
    [
        ("word", "other"),
        ("type", "V"),
        ("snapshot_version", "15"),
        ("final_level", "1"),
        ("final_level", "6"),
        ("protected", "1"),
        ("previous_level", "3"),
        ("upload_allowed", "1"),
    ],
)
def test_refuse_drift_or_unsafe_change(field, value):
    db, row = sample(1, "a")
    with pytest.raises(ValueError):
        simulate([db], [dict(row, **{field: value})], [], [])


def test_reject_incomplete_hold_or_duplicate_id():
    db, rows = map(
        list,
        zip(sample(1, "a", review="pos_review"), sample(2, "a", review="pos_review")),
    )
    with pytest.raises(ValueError):
        simulate(db, rows, rows[:1], [])
    with pytest.raises(ValueError):
        simulate(db * 2, rows * 2, rows, [])


def test_refuse_protected_and_non_four_source():
    db, row = sample(1, "a")
    guard = dict(word_id="1", word="a", type="N", expected_level="4")
    with pytest.raises(ValueError):
        simulate([db], [dict(row, protected="1")], [], [guard])
    db, row = sample(1, "b", old="3")
    with pytest.raises(ValueError):
        simulate([db], [row], [], [])


def test_offline_roundtrip_and_stale_preconditions():
    verify = runpy.run_path(
        str(
            Path(__file__).parents[1]
            / "docs/research/2026-12-22-nemotron-guarded-batch/verify.py"
        )
    )["roundtrip"]
    db, row = sample(1, "a")
    data = simulate([db], [row], [], [])
    verify([db], **data)
    with pytest.raises(ValueError):
        verify([dict(db, version="45")], **data)
    with pytest.raises(ValueError):
        verify([db], **dict(data, rollback=[]))
    with pytest.raises(ValueError):
        verify(
            [db], **dict(data, rollback=[dict(data["rollback"][0], restore_level="1")])
        )
