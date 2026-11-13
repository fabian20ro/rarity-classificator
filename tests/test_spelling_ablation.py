"""Saved CSV to offline spelling/sense comparison."""

import csv
import hashlib
import json

import pytest

from tests.test_exact_form import write_csv


def saved(
    root,
    text="ata ori ața",
    spans=((0, 3),),
    pos="compatible",
    reference="compatible",
    cohort="150",
    candidates=1,
    old="incompatible",
):
    folder = root / "saved"
    folder.mkdir()
    common = dict(context_id="c", word_id=1, word="ata")
    joined = dict(common, cohort=cohort, reference=reference)
    write_csv(
        folder / "comparison.csv",
        [
            dict(
                joined,
                occurrences=len(spans),
                pair_calls=len(spans) * candidates,
                normal_sense="incompatible" if candidates else "unclear",
                luna_sense="compatible" if candidates else "unclear",
                normal_prediction="incompatible",
                luna_prediction=old,
            )
        ],
    )
    write_csv(
        folder / "occurrences.csv",
        [
            dict(context_id="c", occurrence_id=f"c:{a}-{b}", candidate_count=candidates)
            for a, b in spans
        ],
    )
    contexts = write_csv(root / "contexts.csv", [dict(common, context=text)])
    controls = write_csv(
        root / "comparison.csv",
        [dict(joined, spelling_prediction="incompatible", category_compatibility=pos)],
    )
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    (folder / "report.json").write_text(
        json.dumps(
            dict(
                schema="codex-sense-comparison-v1",
                selected_contexts=1,
                selected_occurrences=len(spans),
                pairs=len(spans) * candidates,
                inputs={str(p): digest(p) for p in [contexts, controls]},
            )
        )
    )
    (folder / "replay-verification.json").write_text(
        json.dumps(
            dict(
                files={
                    name: digest(folder / name)
                    for name in ["comparison.csv", "occurrences.csv", "report.json"]
                }
            )
        )
    )
    return folder, contexts, controls, root / "result"


def test_replacing_spelling_recovers_only_the_supported_sense(tmp_path):
    from classificator.evaluation.spelling_ablation import simulate

    inputs = saved(tmp_path)
    simulate(*inputs)
    with (inputs[-1] / "comparison.csv").open() as stream:
        (row,) = csv.DictReader(stream)
    assert [
        row[k]
        for k in (
            "d1_spelling_d1_sense",
            "exact_spelling_d1_sense",
            "d1_spelling_luna_sense",
            "exact_spelling_luna_sense",
        )
    ] == ["incompatible", "incompatible", "incompatible", "compatible"]


@pytest.mark.parametrize(
    "text,spans",
    [
        ("ata ori ața", ((0, 3), (8, 11))),
        ("atașat", ((0, 3),)),
        ("gata", ((1, 4),)),
        ("ata\u0306", ((0, 3),)),
        ("Ata", ((0, 3),)),
    ],
)
def test_exact_check_uses_every_frozen_whole_token_without_spelling_repair(tmp_path, text, spans):
    from classificator.evaluation.spelling_ablation import simulate

    inputs = saved(tmp_path, text, spans)
    simulate(*inputs)
    with (inputs[-1] / "comparison.csv").open() as stream:
        (row,) = csv.DictReader(stream)
    assert row["exact_spelling"] == "incompatible"


def test_prior_replay_binds_both_saved_senses_and_source_context(tmp_path):
    from classificator.evaluation.spelling_ablation import simulate

    inputs = saved(tmp_path)
    path = inputs[1]
    path.write_bytes(path.read_bytes().replace(b"ata ori", b"apa ori"))
    with pytest.raises(ValueError, match="hash"):
        simulate(*inputs)
    assert not inputs[-1].exists()


def test_reconstructed_control_must_match_each_saved_hybrid(tmp_path):
    from classificator.evaluation.spelling_ablation import simulate

    inputs = saved(tmp_path, old="unclear")
    with pytest.raises(ValueError, match="control"):
        simulate(*inputs)
    assert not inputs[-1].exists()


@pytest.mark.parametrize(
    "ref,cohort", [("compatible", "150"), ("incompatible", "50"), ("unclear", "50")]
)
def test_report_counts_new_acceptances_against_their_own_reference(tmp_path, ref, cohort):
    from classificator.evaluation.spelling_ablation import simulate

    report = simulate(*saved(tmp_path, reference=ref, cohort=cohort))
    group = report["cohorts"][cohort]["with_senses"]
    assert group["luna_sense"]["gained"][ref] == 1
    assert sum(group["d1_sense"]["gained"].values()) == 0
    assert group["luna_sense"]["exact_spelling"]["confusion"][ref]["compatible"] == 1


def test_definitionless_occurrence_keeps_abstention_in_total(tmp_path):
    from classificator.evaluation.spelling_ablation import simulate

    report = simulate(*saved(tmp_path, candidates=0))
    groups = report["cohorts"]["150"]
    assert groups["all"]["luna_sense"]["exact_spelling"]["abstentions"] == 1
    assert groups["with_senses"]["luna_sense"]["exact_spelling"]["n"] == 0
    assert groups["without_senses"]["d1_sense"]["exact_spelling"]["abstentions"] == 1


def test_incomplete_repeated_occurrence_grid_cannot_pass_vacuously(tmp_path):
    from classificator.evaluation.spelling_ablation import simulate

    inputs = saved(tmp_path, "ata ata", ((0, 3), (4, 7)))
    path = inputs[0] / "occurrences.csv"
    with path.open() as stream:
        rows = list(csv.DictReader(stream))
    write_csv(path, rows[:1])
    proof = inputs[0] / "replay-verification.json"
    value = json.loads(proof.read_text())
    value["files"][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    proof.write_text(json.dumps(value))
    with pytest.raises(ValueError, match="grid"):
        simulate(*inputs)
