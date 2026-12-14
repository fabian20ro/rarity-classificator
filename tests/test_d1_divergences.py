import pytest
from tests.test_d1_temperature import read
from tests.test_d1_temperature import write
from classificator.evaluation.d1_divergences import audit


def inputs(root):
    source = root / "coverage.csv"
    evidence = root / "evidence.csv"
    row = dict(
        word_id="1",
        word="ață",
        cohort="unlabelled",
        documents=2,
        baseline=4,
        documents_only=3,
        signal=4,
        d1_calibrated=3,
    )
    write(
        source, [row, dict(row, word_id="2", cohort="reviewed"), dict(row, word_id="3", signal=3)]
    )
    write(
        evidence,
        [
            dict(
                word_id="1",
                word="ață",
                q2=0.3,
                q3=0.2,
                gpt=2,
                lexical="unknown",
                distinct_passages=1,
                distinct_hosts=2,
                corola_count=13,
            )
        ],
    )
    return source, evidence


def test_only_unreviewed_disagreements_and_no_positive_claim_from_duplicate(tmp_path):
    rows, report = audit(*inputs(tmp_path))
    assert len(rows) == 1
    assert rows[0]["lexical"] == "unknown"
    assert rows[0]["blocker"] == "gap"
    assert report["gpt_1_2"] == 1
    assert report["distinct_with_corola_and_gpt_1_2"] == 0
    assert "corola_count" not in rows[0]


@pytest.mark.parametrize(
    "key,value",
    [
        ("word", "ata"),
        ("word_id", "3"),
        ("gpt", "0"),
        ("corola_count", "-1"),
        ("distinct_hosts", "0"),
        ("lexical", ""),
    ],
)
def test_bad_identity_or_signals_abort(tmp_path, key, value):
    source, path = inputs(tmp_path)
    row = read(path)[0]
    row[key] = value
    write(path, [row])
    with pytest.raises(ValueError):
        audit(source, path)


def test_separate_margin_from_gap_and_no_inferred_clearance(tmp_path):
    source, path = inputs(tmp_path)
    write(source, [dict(read(source)[0], d1_calibrated=2)])
    write(path, [dict(read(path)[0], distinct_passages=2, q2=0.6, q3=0.45)])
    rows, report = audit(source, path)
    assert rows[0]["blocker"] == "margin"
    assert report["distinct_with_corola_and_gpt_1_2"] == 1
    assert report["lexical_among_distinct_gpt_1_2"] == {"unknown": 1}


def test_gap_can_block_a_directionally_supported_change(tmp_path):
    rows, report = audit(*inputs(tmp_path))
    assert rows[0]["lower_support"] == 1
    assert report["lower_support_by_gpt"] == {"2": 1}


def test_lexical_projection_matches_only_observed_category(tmp_path):
    import json
    from classificator.evaluation.d1_divergences import lexical_flags

    path = tmp_path / "lexical.csv"
    rare = dict(pos="verb", usage_labels=["rar"], number_restriction="")
    noun = dict(pos="substantiv neutru", usage_labels=[], number_restriction="")
    write(
        path, [dict(word_id="1", word="plici", evidence_json=json.dumps(dict(senses=[rare, noun])))]
    )
    assert lexical_flags(path, {"1": ("plici", "noun")}) == {"1": "unmarked"}
    assert lexical_flags(path, {"1": ("plici", "infinitive")}) == {"1": "restricted"}
    assert lexical_flags(path, {"1": ("plici", "adjective")}) == {"1": "unknown"}
