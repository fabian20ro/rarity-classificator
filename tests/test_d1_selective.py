"""Public offline CSV experiment, no labels in lexical inputs."""

from tests.test_d1_temperature import fixture, read, write
from classificator.evaluation.d1_selective import evaluate_selective


def test_selective_requires_both_signals_and_caps_moves(tmp_path):
    source = fixture(tmp_path / "in", [0.8, 0.05, 0.05, 0.05, 0.05], [1, 1, 1])
    evidence = tmp_path / "lexical.csv"
    write(
        evidence,
        [
            dict(
                word_id=r["word_id"],
                word=r["word"],
                literal_unmarked=2 if i else 0,
                restricted_only=0,
            )
            for i, r in enumerate(read(source / "features.csv"))
        ],
    )
    evaluate_selective(source, source / "references.csv", evidence, tmp_path / "out")
    rows = read(tmp_path / "out/predictions.csv")
    assert len(rows) == 11
    assert rows[0]["distribution"] == "3"
    assert rows[0]["selective"] == "4"
    assert rows[1]["selective"] == "3"
    assert rows[1]["baseline"] == "4"
    assert rows[1]["d1_calibrated"] == "1"


def test_rejects_misaligned_lexical_inputs(tmp_path):
    import pytest

    source = fixture(tmp_path / "in")
    evidence = tmp_path / "lexical.csv"
    write(
        evidence,
        [
            dict(word_id=r["word_id"], word="wrong", literal_unmarked=2, restricted_only=0)
            for r in read(source / "features.csv")
        ],
    )
    with pytest.raises(ValueError, match="identity"):
        evaluate_selective(source, source / "references.csv", evidence, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_no_distribution_support_preserves_baseline_and_reports_both_lots(tmp_path):
    source = fixture(tmp_path / "in", [0.2] * 5, [1, 1, 1])
    evidence = tmp_path / "lexical.csv"
    write(
        evidence,
        [
            dict(word_id=r["word_id"], word=r["word"], literal_unmarked=2, restricted_only=0)
            for r in read(source / "features.csv")
        ],
    )
    report = evaluate_selective(source, source / "references.csv", evidence, tmp_path / "out")
    assert report["cohorts"]["150"]["selective"]["all"]["severe"] == 9
    assert report["changes"]["150"]["selective"] == 0
    assert report["changes"]["50"]["selective"] == 2
    assert report["automatic_promotion"] is False


def test_extract_requires_literal_evidence_and_respects_missing_pos(tmp_path):
    import json
    from classificator.evaluation.d1_selective import extract_signals
    from classificator.models import BaseWordRow

    items = [BaseWordRow(i, w, "N") for i, w in enumerate(["abc", "xyz", "alt"], 1)]
    data = []
    for item in items:
        senses = [
            dict(
                pos="substantiv",
                definition=d,
                grammar=[],
                context=[],
                context_incomplete=False,
                number_restriction="",
                usage_labels=[] if item.word_id == 1 else ["regional"],
                form_relation=dict(
                    exact_form=item.word, source_heading=item.word, relation="literal_heading"
                ),
            )
            for d in ["first", "second", "first"]
        ]
        value = dict(
            coverage="source_bounded_not_exhaustive",
            valid_pos=["substantiv"] + (["verb"] if item.word_id == 3 else []),
            senses=senses,
        )
        data.append(dict(word_id=item.word_id, word=item.word, evidence_json=json.dumps(value)))
    write(tmp_path / "data.csv", data)
    rows = extract_signals(tmp_path / "data.csv", items)
    assert [(r["literal_unmarked"], r["restricted_only"]) for r in rows] == [(2, 0), (0, 1), (0, 0)]


def test_challenge_labels_never_change_override_decisions(tmp_path):
    source = fixture(tmp_path / "in", [0.8, 0.05, 0.05, 0.05, 0.05], [1, 1, 1])
    evidence = tmp_path / "lexical.csv"
    write(
        evidence,
        [
            dict(word_id=r["word_id"], word=r["word"], literal_unmarked=2, restricted_only=0)
            for r in read(source / "features.csv")
        ],
    )
    refs = source / "references.csv"
    evaluate_selective(source, refs, evidence, tmp_path / "before")
    labels = read(refs)
    for row in labels[-2:]:
        row["human_level"] = "5"
    write(refs, labels)
    evaluate_selective(source, refs, evidence, tmp_path / "after")

    def decisions(path):
        return [r["selective"] for r in read(path / "predictions.csv")]

    assert decisions(tmp_path / "before") == decisions(tmp_path / "after")


def test_both_runs_match_frozen_severe_transitions(tmp_path):
    from pathlib import Path

    base = Path(__file__).resolve().parents[1] / "docs/research"
    nov = base / "2026-11-08-d1-score-v3/inputs"
    dec = base / "2026-12-14-d1-replay"
    signals = base / "2026-12-14-d1-selective/signals.csv"
    choices = []
    for name, source in [("nov", nov), ("dec", dec)]:
        report = evaluate_selective(source, nov / "references.csv", signals, tmp_path / name)
        assert report["paired"]["150"]["selective"]["all"] == dict(
            severe_avoided=0, severe_introduced=1
        )
        assert report["paired"]["50"]["selective"]["all"] == dict(
            severe_avoided=1, severe_introduced=0
        )
        assert report["decisions"]["baseline"]["passes"] is False
        choices.append([r["selective"] for r in read(tmp_path / name / "predictions.csv")])
    assert len(choices[0]) == 200 and choices[0] == choices[1]
