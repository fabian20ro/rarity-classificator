import csv
import hashlib
import json

import pytest

from tests.test_exact_form import write_csv


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def inputs(root, specifications):
    """One form, with one or more occurrences and (sense, D1, Luna) per occurrence."""
    saved = root / "saved"
    saved.mkdir()
    contexts, controls, comparisons, occurrences, pairs = [], [], [], [], []
    for i, spec in enumerate(specifications):
        cid = f"c{i}"
        word = spec.get("word", "ata")
        common = dict(context_id=cid, word_id=spec.get("word_id", 1), word=word)
        group = spec.get("senses", [[("sense", "supported", "supported")]])
        joined = dict(
            common, cohort=spec.get("cohort", "150"), reference=spec.get("reference", "compatible")
        )
        contexts.append(
            dict(common, context=" ".join([word] * len(group)), document_sha256=digest(spec["doc"]))
        )
        controls.append(
            dict(
                joined,
                spelling_prediction="compatible",
                category_compatibility=spec.get("pos", "compatible"),
            )
        )
        labels = {}
        for model, ix in [("normal", 1), ("luna", 2)]:
            by_occ = []
            for candidates in group:
                values = [v[ix] for v in candidates]
                by_occ.append(
                    "compatible"
                    if "supported" in values
                    else "incompatible"
                    if values and set(values) == {"contradicted"}
                    else "unclear"
                )
            label = (
                "incompatible"
                if "incompatible" in by_occ
                else "compatible"
                if set(by_occ) == {"compatible"}
                else "unclear"
            )
            labels[model + "_sense"] = label
            labels[model + "_prediction"] = (
                "incompatible" if spec.get("pos") == "incompatible" else label
            )
        comparisons.append(
            dict(joined, occurrences=len(group), pair_calls=sum(map(len, group)), **labels)
        )
        for j, candidates in enumerate(group):
            offset = j * (len(word) + 1)
            oid = f"{cid}:{offset}-{offset + len(word)}"
            occurrences.append(
                dict(context_id=cid, occurrence_id=oid, candidate_count=len(candidates))
            )
            for k, (sense, d1, luna) in enumerate(candidates):
                pairs.append(
                    dict(
                        common,
                        occurrence_id=oid,
                        pair_id=digest(oid + str(k)),
                        sense_index=k,
                        sense_sha256=digest(sense),
                        normal=d1,
                        prediction=luna,
                    )
                )
    paths = [
        write_csv(root / "contexts.csv", contexts),
        write_csv(root / "comparison.csv", controls),
    ]
    for name, rows in [("comparison", comparisons), ("occurrences", occurrences), ("pairs", pairs)]:
        write_csv(saved / (name + ".csv"), rows)
    file_hash = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    (saved / "report.json").write_text(
        json.dumps(
            dict(
                schema="codex-sense-comparison-v1",
                selected_contexts=len(contexts),
                selected_occurrences=len(occurrences),
                pairs=len(pairs),
                inputs={str(p): file_hash(p) for p in paths},
            )
        )
    )
    (saved / "replay-verification.json").write_text(
        json.dumps(dict(files={p.name: file_hash(p) for p in saved.iterdir()}))
    )
    return saved, *paths, root / "result"


def decisions(root, specs):
    from classificator.evaluation.document_confirmation import simulate

    args = inputs(root, specs)
    report = simulate(*args)
    with (args[-1] / "comparison.csv").open() as stream:
        return list(csv.DictReader(stream)), report


def test_only_distinct_documents_supporting_the_same_sense_confirm(tmp_path):
    rows, _ = decisions(
        tmp_path,
        [
            dict(doc="a"),
            dict(doc="b"),
            dict(doc="c", senses=[[("other", "supported", "supported")]]),
        ],
    )
    assert [r["luna_after"] for r in rows] == ["compatible", "compatible", "unclear"]


def test_accepted_partner_can_be_audit_rejected_but_must_pass_same_model_and_pos(tmp_path):
    rows, report = decisions(
        tmp_path,
        [
            dict(doc="a"),
            dict(
                doc="b", reference="incompatible", senses=[[("sense", "contradicted", "supported")]]
            ),
            dict(doc="c", pos="incompatible"),
        ],
    )
    assert [r["d1_after"] for r in rows] == ["unclear", "incompatible", "incompatible"]
    assert [r["luna_after"] for r in rows] == ["compatible", "compatible", "incompatible"]
    assert report["cohorts"]["150"]["luna"]["rejected_retained"] == 1


def test_repeated_spans_in_one_document_cannot_confirm_each_other(tmp_path):
    rows, report = decisions(
        tmp_path, [dict(doc="a", senses=[[("sense", "supported", "supported")]] * 2), dict(doc="a")]
    )
    assert [r["luna_after"] for r in rows] == ["unclear", "unclear"]
    assert report["cohorts"]["150"]["single_document_forms"] == 1
    assert report["cohorts"]["150"]["luna"]["eligible_lost"] == 2


def test_each_occurrence_needs_a_partner_and_records_which_sense_matched(tmp_path):
    spec = [
        dict(
            doc="a",
            senses=[[("sense", "supported", "supported")], [("other", "supported", "supported")]],
        ),
        dict(doc="b"),
    ]
    rows, _ = decisions(tmp_path, spec)
    assert [r["luna_after"] for r in rows] == ["unclear", "compatible"]
    with (tmp_path / "result" / "witnesses.csv").open() as stream:
        proofs = list(csv.DictReader(stream))
    matched = [p for p in proofs if p["model"] == "luna" and p["context_id"] == "c0"]
    assert [(p["occurrence_id"], p["sense_sha256"], p["other_context_id"]) for p in matched] == [
        ("c0:0-3", digest("sense"), "c1")
    ]


@pytest.mark.parametrize(
    "other", [dict(cohort="50"), dict(word="ața", word_id=2), dict(pos="incompatible")]
)
def test_support_does_not_cross_cohort_form_or_pos(tmp_path, other):
    rows, _ = decisions(tmp_path, [dict(doc="a"), dict(doc="b", **other)])
    assert rows[0]["luna_after"] == "unclear"


def test_unconfirmed_single_document_unresolved_and_definitionless_remain_visible(tmp_path):
    rows, report = decisions(
        tmp_path, [dict(doc="a", reference="unclear"), dict(doc="b", senses=[[]])]
    )
    assert [r["luna_after"] for r in rows] == ["unclear", "unclear"]
    assert report["cohorts"]["150"]["luna"]["unresolved_removed"] == 1


def test_changed_native_pair_grid_rejected_before_publication(tmp_path):
    from classificator.evaluation.document_confirmation import simulate

    args = inputs(tmp_path, [dict(doc="a"), dict(doc="b")])
    path = args[0] / "pairs.csv"
    path.write_bytes(path.read_bytes().replace(b"supported", b"contradicted"))
    with pytest.raises(ValueError, match="hash"):
        simulate(*args)
    assert not args[-1].exists()


def test_sense_judgment_must_belong_to_the_frozen_occurrence(tmp_path):
    from classificator.evaluation.document_confirmation import simulate

    args = inputs(tmp_path, [dict(doc="a"), dict(doc="b")])
    path = args[0] / "pairs.csv"
    with path.open() as stream:
        pairs = list(csv.DictReader(stream))
    pairs[1]["occurrence_id"] = pairs[0]["occurrence_id"]
    write_csv(path, pairs)
    proof = args[0] / "replay-verification.json"
    value = json.loads(proof.read_text())
    value["files"]["pairs.csv"] = hashlib.sha256(path.read_bytes()).hexdigest()
    proof.write_text(json.dumps(value))
    with pytest.raises(ValueError, match="occurrence"):
        simulate(*args)
    assert not args[-1].exists()
