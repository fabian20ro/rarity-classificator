"""The 150/50 evidence export carries source-bounded corroboration as metadata."""

import json

from classificator.evaluation.occurrence_evidence import _digest
from classificator.evaluation.usage_evidence import build_usage_evidence
from tests.test_usage_evidence import setup, add_contexts, read, write, sha


def fixture(root, selected=(0, 1, 2), passages=None):
    args = setup(root)
    if passages is None:
        passages = [
            ("ata", "a", "ata câștigă"),
            ("ata", "b", "ata în joc"),
            ("ață", "c", "ață albă"),
        ]
    add_contexts(
        args,
        [
            dict(
                word=word,
                url=f"https://{letter}.ro/",
                year="2023",
                sha256=letter * 64,
                context=text,
            )
            for word, letter, text in passages
        ],
        [("eligible", "sens local")] * 3,
    )
    base = root / "base"
    build_usage_evidence(*args, base)
    saved = root / "saved"
    saved.mkdir()
    lexical = {
        r["word"]: json.loads(r["evidence_json"])["senses"][0]
        for r in read(args[0] / "lexical.csv")
    }
    controls, comp, occ, pairs = [], [], [], []
    for i, r in enumerate(read(base / "contexts.csv")):
        if i not in selected:
            continue
        ctx = r["context_id"]
        word = r["word"]
        common = {k: r[k] for k in ["word", "word_id", "context_id"]}
        group = dict(common, cohort="150" if word == "ata" else "50", reference="compatible")
        controls.append(
            dict(group, spelling_prediction="compatible", category_compatibility="compatible")
        )
        comp.append(
            dict(
                group,
                occurrences=1,
                pair_calls=1,
                normal_sense="compatible",
                luna_sense="compatible",
                normal_prediction="compatible",
                luna_prediction="compatible",
            )
        )
        oid = f"{ctx}:0-{len(word)}"
        occ.append(dict(context_id=ctx, occurrence_id=oid, candidate_count=1))
        pairs.append(
            dict(
                common,
                occurrence_id=oid,
                sense_sha256=_digest(lexical[word]),
                sense_index=0,
                normal="supported",
                prediction="supported",
            )
        )
    pos = root / "comparison.csv"
    write(pos, controls)
    for name, rows in [("comparison", comp), ("occurrences", occ), ("pairs", pairs)]:
        write(saved / (name + ".csv"), rows)
    (saved / "report.json").write_text(
        json.dumps(
            dict(
                schema="codex-sense-comparison-v1",
                selected_contexts=len(comp),
                selected_occurrences=len(occ),
                pairs=len(pairs),
                inputs={str(p): sha(p) for p in [base / "contexts.csv", pos]},
            )
        )
    )
    (saved / "replay-verification.json").write_text(
        json.dumps(dict(files={p.name: sha(p) for p in saved.iterdir()}))
    )
    return args, (saved, pos), base


def test_usage_export_attaches_the_actual_occurrence_document_and_sense(tmp_path):
    args, confirmation, base = fixture(tmp_path)
    out = tmp_path / "enriched"
    build_usage_evidence(*args, out, document_confirmation=confirmation)
    a, b, single = read(out / "contexts.csv")
    expected = read(confirmation[0] / "pairs.csv")[0]
    links = json.loads(a["document_witnesses_json"])
    assert [
        (
            w["model"],
            w["occurrence_id"],
            w["sense_sha256"],
            w["other_document_sha256"],
            w["other_context_id"],
        )
        for w in links
    ] == [
        (model, expected["occurrence_id"], expected["sense_sha256"], "b" * 64, b["context_id"])
        for model in ["d1", "luna"]
    ]
    assert a["document_sha256"] == "a" * 64
    assert a["luna_confirmation"] == "confirmed"
    assert single["decision"] == "eligible"
    assert json.loads(single["document_witnesses_json"]) == []
    assert single["luna_confirmation"] == "unconfirmed"
    assert (base / "prompt-evidence.jsonl").read_bytes() == (
        out / "prompt-evidence.jsonl"
    ).read_bytes()


def test_export_marks_single_source_and_single_selected_document_independently(tmp_path):
    args, confirmation, _ = fixture(tmp_path, selected=(0,))
    out = tmp_path / "enriched"
    coverage = build_usage_evidence(*args, out, document_confirmation=confirmation)
    a, single = read(out / "evidence.csv")
    assert (
        a["source_documents"],
        a["source_single_document"],
        a["selected_documents"],
        a["selected_single_document"],
    ) == ("2", "False", "1", "True")
    assert (
        single["source_documents"],
        single["source_single_document"],
        single["selected_documents"],
        single["selected_single_document"],
    ) == ("1", "True", "0", "False")
    assert coverage["cohorts"]["150"]["selected_single_document_forms"] == 1
    assert coverage["cohorts"]["50"]["source_single_document_forms"] == 1
    assert read(out / "contexts.csv")[1]["luna_confirmation"] == "not_evaluated"


def test_export_keeps_forms_with_zero_retained_documents(tmp_path):
    args, confirmation, _ = fixture(tmp_path, selected=(0,), passages=[("ata", "a", "ata în joc")])
    out = tmp_path / "enriched"
    build_usage_evidence(*args, out, document_confirmation=confirmation)
    empty = read(out / "evidence.csv")[1]
    assert (
        empty["source_documents"],
        empty["source_single_document"],
        empty["selected_documents"],
    ) == ("0", "False", "0")


def test_export_rejects_a_link_to_a_sense_absent_from_the_exported_lexicon(tmp_path):
    import pytest

    args, confirmation, _ = fixture(tmp_path)
    lexical = args[0] / "lexical.csv"
    rows = read(lexical)
    value = json.loads(rows[0]["evidence_json"])
    value["senses"][0]["definition"] = "Alt sens."
    rows[0]["evidence_json"] = json.dumps(value)
    write(lexical, rows)
    targets = args[0] / "targets.json"
    updated = json.loads(targets.read_text())
    updated["lexical_sha256"] = sha(lexical)
    targets.write_text(json.dumps(updated))
    with pytest.raises(ValueError, match="sense"):
        build_usage_evidence(*args, tmp_path / "enriched", document_confirmation=confirmation)
    assert not (tmp_path / "enriched").exists()
