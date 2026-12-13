import json
from pathlib import Path

from classificator.evaluation.dataset import _sha256
from tests.test_exact_form import write_csv
from tests.test_usage_evidence import read


def sense(pos="substantiv", number="", grammar=None):
    return dict(
        pos=pos,
        definition="Sens local de test.",
        number_restriction=number,
        grammar=grammar or [],
        context=[],
        context_incomplete=False,
    )


def fixture(tmp_path, *, word="formă", text="formă", senses=None, morph=None):
    ctx, lex, base = [tmp_path / p for p in ["contexts.csv", "lexical.csv", "comparison.csv"]]
    write_csv(
        ctx,
        [
            dict(
                context_id="c1",
                word_id=1,
                word=word,
                context=text,
                decision="eligible",
                observed_pos="substantiv",
                reason="AUDIT_SECRET",
            )
        ],
    )
    value = dict(
        coverage="source_bounded_not_exhaustive",
        valid_pos=["substantiv"],
        senses=senses if senses is not None else [sense()],
    )
    write_csv(lex, [dict(word_id=1, word=word, evidence_json=json.dumps(value))])
    start = text.index(word)
    occurrence = dict(
        text=word,
        start=start,
        end=start + len(word),
        pos="NOUN",
        tag="test",
        morph=morph or {},
        dep="ROOT",
        lemma=word,
        category="noun",
    )
    write_csv(
        base,
        [
            dict(
                context_id="c1",
                word_id=1,
                word=word,
                cohort="150",
                observed_pos="noun",
                prediction="compatible",
                reference="compatible",
                occurrences_json=json.dumps([occurrence]),
                alignment="unique",
            )
        ],
    )
    bind_sources(ctx, lex, base)
    return ctx, lex, base


def bind_sources(ctx, lex, base):
    (base.parent / "report.json").write_text(
        json.dumps(
            dict(
                schema="spacy-pos-comparison-v1",
                inputs={str(p.resolve()): _sha256(p) for p in [ctx, lex]},
            )
        )
    )


def ro_detector(text):
    return dict(language="ro", score=-10.0, runner_up="it", margin=2.0)


def test_csv_links_each_sense_to_the_observed_occurrence_without_certifying_meaning(tmp_path):
    from classificator.evaluation.occurrence_evidence import build_occurrence_evidence

    ctx, lex, base = fixture(tmp_path, senses=[sense(), sense("adjectiv")])
    build_occurrence_evidence(ctx, lex, base, tmp_path / "out", detector=ro_detector, model={})
    rows = read(tmp_path / "out/links.csv")
    assert [(r["sense_index"], r["pos_status"], r["status"]) for r in rows] == [
        ("0", "match", "candidate"),
        ("1", "mismatch", "excluded"),
    ]
    assert rows[0]["occurrence_id"] == "c1:0-5"
    assert rows[0]["semantic_status"] == "unverified"
    assert json.loads(rows[0]["sense_json"])["definition"] == "Sens local de test."


import pytest


@pytest.mark.parametrize(
    "number,morph,grammar,expected,status",
    [
        ("plural", {"Number": "Sing"}, [], "mismatch", "excluded"),
        ("plural", {"Number": "Plur"}, [], "match", "candidate"),
        ("singular", {}, [], "unclear", "unclear"),
        ("singular", {"Number": "Sing,Plur"}, [], "unclear", "unclear"),
        ("singular", {"Number": "Sing"}, ["plural", "singular"], "match", "candidate"),
        ("", {"Number": "Sing"}, ["plural"], "not_restricted", "candidate"),
    ],
)
def test_only_explicit_number_restriction_is_enforced_per_sense(
    tmp_path, number, morph, grammar, expected, status
):
    from classificator.evaluation.occurrence_evidence import build_occurrence_evidence

    ctx, lex, base = fixture(tmp_path, senses=[sense(number=number, grammar=grammar)], morph=morph)
    build_occurrence_evidence(ctx, lex, base, tmp_path / "out", detector=ro_detector, model={})
    row = read(tmp_path / "out/links.csv")[0]
    assert (row["number_status"], row["status"]) == (expected, status)
    assert json.loads(row["sense_json"])["grammar"] == grammar
    assert row["restriction_scope"] == "explicit_number_only"


def test_number_restrictions_from_different_senses_are_not_combined(tmp_path):
    from classificator.evaluation.occurrence_evidence import build_occurrence_evidence

    ctx, lex, base = fixture(
        tmp_path,
        senses=[sense(number="plural"), sense(number="singular")],
        morph={"Number": "Sing"},
    )
    build_occurrence_evidence(ctx, lex, base, tmp_path / "out", detector=ro_detector, model={})
    assert [r["status"] for r in read(tmp_path / "out/links.csv")] == ["excluded", "candidate"]


def test_missing_senses_preserve_occurrence_without_fabricating_a_sense(tmp_path):
    from classificator.evaluation.occurrence_evidence import build_occurrence_evidence

    ctx, lex, base = fixture(tmp_path, senses=[])
    build_occurrence_evidence(ctx, lex, base, tmp_path / "out", detector=ro_detector, model={})
    assert read(tmp_path / "out/links.csv") == []
    row = read(tmp_path / "out/occurrences.csv")[0]
    assert row["candidate_senses"] == "0"
    assert row["binding_status"] == "no_local_senses"


def test_two_occurrences_keep_different_sense_candidates(tmp_path):
    from classificator.evaluation.occurrence_evidence import build_occurrence_evidence

    ctx, lex, base = fixture(tmp_path, text="formă formă", senses=[sense(), sense("adjectiv")])
    rows = read(base)
    tokens = json.loads(rows[0]["occurrences_json"])
    second = dict(tokens[0], start=6, end=11, pos="ADJ", category="adjective")
    rows[0].update(
        occurrences_json=json.dumps(tokens + [second]),
        observed_pos="unclear",
        alignment="multiple_categories",
    )
    write_csv(base, rows)
    build_occurrence_evidence(ctx, lex, base, tmp_path / "out", detector=ro_detector, model={})
    result = read(tmp_path / "out/links.csv")
    assert [
        (r["occurrence_id"], r["sense_index"]) for r in result if r["status"] == "candidate"
    ] == [("c1:0-5", "0"), ("c1:6-11", "1")]
    assert len(read(tmp_path / "out/occurrences.csv")) == 2


def test_url_contained_form_without_aligned_token_is_retained_as_unclear(tmp_path):
    from classificator.evaluation.occurrence_evidence import build_occurrence_evidence

    ctx, lex, base = fixture(tmp_path, word="formă", text="https://formă.ro")
    rows = read(base)
    rows[0].update(occurrences_json="[]", observed_pos="unclear", alignment="tokenization_mismatch")
    write_csv(base, rows)
    build_occurrence_evidence(ctx, lex, base, tmp_path / "out", detector=ro_detector, model={})
    row = read(tmp_path / "out/occurrences.csv")[0]
    assert row["occurrence_id"] == "c1:8-13"
    assert row["binding_status"] == "unaligned"
    assert row["token_json"] == "null"
    assert read(tmp_path / "out/links.csv")[0]["pos_status"] == "unclear"


def test_language_of_target_segment_stays_separate_from_full_fragment(tmp_path):
    from classificator.evaluation.occurrence_evidence import build_occurrence_evidence

    local = "This form belongs to a sentence written in English."
    text = local + "\nAcesta este un fragment în limba română cu suficiente cuvinte."
    ctx, lex, base = fixture(tmp_path, word="form", text=text)
    seen = []

    def detector(value):
        seen.append(value)
        return dict(
            language="en" if value == local else "ro", score=-10.0, runner_up="it", margin=2.0
        )

    build_occurrence_evidence(ctx, lex, base, tmp_path / "out", detector=detector, model={})
    row = read(tmp_path / "out/occurrences.csv")[0]
    assert row["language_status"] == "non_ro_signal"
    assert json.loads(row["language_local_json"])["language"] == "en"
    assert json.loads(row["language_context_json"])["language"] == "ro"
    assert row["language_scope_disagreement"] == "True"
    assert set(seen) == {text, local}
    assert not any("AUDIT_SECRET" in x for x in seen)


def test_short_target_window_cannot_certify_language(tmp_path):
    from classificator.evaluation.occurrence_evidence import build_occurrence_evidence

    ctx, lex, base = fixture(tmp_path)
    build_occurrence_evidence(ctx, lex, base, tmp_path / "out", detector=ro_detector, model={})
    row = read(tmp_path / "out/occurrences.csv")[0]
    assert row["language_status"] == "insufficient_text"


@pytest.mark.parametrize(
    "text,expected",
    [
        ("https://formă.ro", "target_in_url"),
        ("formă", "short_window"),
        ("formă unu unu unu unu și alte câteva cuvinte aici.", "repeated_run"),
        ("O formă este prezentă în acest <b>fragment</b> suficient de lung.", "markup"),
        ("O formă este prezentă în acest fragment suficient de lung.", None),
    ],
)
def test_surface_quality_flags_are_not_semantic_coherence_labels(tmp_path, text, expected):
    from classificator.evaluation.occurrence_evidence import build_occurrence_evidence

    ctx, lex, base = fixture(tmp_path, text=text)
    build_occurrence_evidence(ctx, lex, base, tmp_path / "out", detector=ro_detector, model={})
    row = read(tmp_path / "out/occurrences.csv")[0]
    flags = json.loads(row["quality_flags_json"])
    if expected:
        assert expected in flags
    else:
        assert flags == []
    assert row["semantic_quality"] == "unverified"
    assert row["quality_status"] == ("surface_risk" if flags else "no_surface_flag")


@pytest.mark.parametrize("defect", ["source", "offset", "category", "duplicate", "missing"])
def test_binding_rejects_changed_sources_and_invalid_occurrence_identity(tmp_path, defect):
    from classificator.evaluation.occurrence_evidence import build_occurrence_evidence

    ctx, lex, base = fixture(tmp_path)
    if defect == "source":
        rows = read(ctx)
        rows[0]["context"] = "altă formă"
        write_csv(ctx, rows)
    else:
        rows = read(base)
        if defect == "duplicate":
            rows *= 2
        elif defect == "missing":
            rows = []
        else:
            tokens = json.loads(rows[0]["occurrences_json"])
            if defect == "offset":
                tokens[0]["start"] = 1
            else:
                tokens[0]["category"] = "adjective"
            rows[0]["occurrences_json"] = json.dumps(tokens)
        if rows:
            write_csv(base, rows)
        else:
            base.write_text("context_id,word_id,word,occurrences_json,observed_pos,alignment\n")
    with pytest.raises(ValueError):
        build_occurrence_evidence(ctx, lex, base, tmp_path / "out", detector=ro_detector, model={})
    assert not (tmp_path / "out/links.csv").exists()


def test_detector_failure_is_durable_and_cannot_resume_as_unclear(tmp_path):
    from classificator.evaluation.occurrence_evidence import build_occurrence_evidence

    ctx, lex, base = fixture(tmp_path)

    def broken(text):
        raise OSError("unavailable")

    with pytest.raises(OSError):
        build_occurrence_evidence(ctx, lex, base, tmp_path / "out", detector=broken, model={})
    assert not (tmp_path / "out/occurrences.csv").exists()
    with pytest.raises(ValueError, match="failed"):
        build_occurrence_evidence(ctx, lex, base, tmp_path / "out", detector=ro_detector, model={})


def test_replay_reads_detector_receipts_and_rejects_changed_model(tmp_path):
    from classificator.evaluation.occurrence_evidence import build_occurrence_evidence

    ctx, lex, base = fixture(tmp_path)
    build_occurrence_evidence(
        ctx, lex, base, tmp_path / "out", detector=ro_detector, model={"v": 1}
    )
    before = (tmp_path / "out/occurrences.csv").read_bytes()

    def forbidden(text):
        raise AssertionError("No repeat inference")

    build_occurrence_evidence(ctx, lex, base, tmp_path / "out", detector=forbidden, model={"v": 1})
    assert before == (tmp_path / "out/occurrences.csv").read_bytes()
    with pytest.raises(ValueError, match="changed"):
        build_occurrence_evidence(
            ctx, lex, base, tmp_path / "out", detector=forbidden, model={"v": 2}
        )


def test_comparison_abstains_on_foreign_signal_without_promoting_rejected_context(tmp_path):
    from classificator.evaluation.occurrence_evidence import (
        build_occurrence_evidence,
        compare_occurrences_csv,
    )

    text = "This form belongs to a sentence written in English."
    ctx, lex, base = fixture(tmp_path, word="form", text=text)

    def en_detector(text):
        return dict(language="en", score=-10.0, runner_up="ro", margin=2.0)

    build_occurrence_evidence(ctx, lex, base, tmp_path / "out", detector=en_detector, model={})
    report = compare_occurrences_csv(tmp_path / "out", base, tmp_path / "comparison")
    row = read(tmp_path / "comparison/comparison.csv")[0]
    assert row["baseline_prediction"] == "compatible"
    assert row["binding_prediction"] == "compatible"
    assert row["language_prediction"] == "unclear"
    assert row["quality_prediction"] == "compatible"
    assert row["combined_prediction"] == "unclear"
    assert report["cohorts"]["150"]["combined"]["eligible_acceptances_lost"] == 1
    assert report["cohorts"]["50"]["combined"]["metrics"]["n"] == 0
    assert report["promotion"] == "none_development_diagnostic"


def test_language_tie_is_not_a_foreign_language_signal(tmp_path):
    from classificator.evaluation.occurrence_evidence import build_occurrence_evidence

    ctx, lex, base = fixture(
        tmp_path, text="O formă este prezentă în acest fragment suficient de lung."
    )

    def tied(text):
        return dict(language="en", score=-10.0, runner_up="ro", margin=0.0)

    build_occurrence_evidence(ctx, lex, base, tmp_path / "out", detector=tied, model={})
    assert read(tmp_path / "out/occurrences.csv")[0]["language_status"] == "ambiguous_model"


def test_language_adapter_preserves_rank_scores_at_csv_boundary(tmp_path):
    from classificator.evaluation.occurrence_evidence import (
        build_occurrence_evidence,
        LangidDetector,
    )

    class Identifier:
        def rank(self, text):
            return [("ro", -5.0), ("it", -8.0)]

    ctx, lex, base = fixture(tmp_path)
    build_occurrence_evidence(
        ctx, lex, base, tmp_path / "out", detector=LangidDetector(Identifier()), model={}
    )
    value = json.loads(read(tmp_path / "out/occurrences.csv")[0]["language_local_json"])
    assert value == dict(language="ro", score=-5.0, runner_up="it", margin=3.0)


def test_audit_labels_do_not_change_occurrence_evidence(tmp_path):
    from classificator.evaluation.occurrence_evidence import build_occurrence_evidence

    ctx, lex, base = fixture(
        tmp_path, text="O formă este prezentă în acest fragment suficient de lung."
    )
    build_occurrence_evidence(ctx, lex, base, tmp_path / "first", detector=ro_detector, model={})
    rows = read(ctx)
    rows[0].update(decision="rejected", reason="DIFFERENT_AUDIT", observed_pos="verb")
    write_csv(ctx, rows)
    rows = read(base)
    rows[0]["reference"] = "incompatible"
    write_csv(base, rows)
    bind_sources(ctx, lex, base)
    build_occurrence_evidence(ctx, lex, base, tmp_path / "second", detector=ro_detector, model={})
    for name in ["links.csv", "occurrences.csv"]:
        assert (tmp_path / "first" / name).read_bytes() == (tmp_path / "second" / name).read_bytes()


def test_source_mutation_during_detection_blocks_publication(tmp_path):
    from classificator.evaluation.occurrence_evidence import build_occurrence_evidence

    ctx, lex, base = fixture(tmp_path)

    def mutate(text):
        ctx.write_text(ctx.read_text() + "\n")
        return ro_detector(text)

    with pytest.raises(ValueError, match="changed"):
        build_occurrence_evidence(ctx, lex, base, tmp_path / "out", detector=mutate, model={})
    assert not (tmp_path / "out/manifest.json").exists()
    assert not (tmp_path / "out/links.csv").exists()


def test_comparison_never_promotes_a_previous_abstention(tmp_path):
    from classificator.evaluation.occurrence_evidence import (
        build_occurrence_evidence,
        compare_occurrences_csv,
    )

    ctx, lex, base = fixture(
        tmp_path, text="O formă este prezentă în acest fragment suficient de lung."
    )
    rows = read(base)
    rows[0]["prediction"] = "unclear"
    write_csv(base, rows)
    build_occurrence_evidence(ctx, lex, base, tmp_path / "out", detector=ro_detector, model={})
    compare_occurrences_csv(tmp_path / "out", base, tmp_path / "report-out")
    row = read(tmp_path / "report-out/comparison.csv")[0]
    assert all(
        row[k + "_prediction"] == "unclear"
        for k in ["baseline", "binding", "language", "quality", "combined"]
    )


def test_report_replay_is_identical_and_tampering_is_rejected(tmp_path):
    from classificator.evaluation.occurrence_evidence import (
        build_occurrence_evidence,
        compare_occurrences_csv,
    )

    ctx, lex, base = fixture(tmp_path)
    build_occurrence_evidence(ctx, lex, base, tmp_path / "out", detector=ro_detector, model={})
    for name in ["one", "two"]:
        compare_occurrences_csv(tmp_path / "out", base, tmp_path / name)
    for name in ["comparison.csv", "report.json"]:
        assert (tmp_path / "one" / name).read_bytes() == (tmp_path / "two" / name).read_bytes()
    path = tmp_path / "out/occurrences.csv"
    path.write_text(path.read_text() + "\n")
    with pytest.raises(ValueError, match="changed"):
        compare_occurrences_csv(tmp_path / "out", base, tmp_path / "three")


def test_number_exclusion_and_unchecked_grammar_are_reported_separately(tmp_path):
    from classificator.evaluation.occurrence_evidence import (
        build_occurrence_evidence,
        compare_occurrences_csv,
    )

    ctx, lex, base = fixture(
        tmp_path, senses=[sense(number="plural", grammar=["reflexiv"])], morph={"Number": "Sing"}
    )
    build_occurrence_evidence(ctx, lex, base, tmp_path / "out", detector=ro_detector, model={})
    report = compare_occurrences_csv(tmp_path / "out", base, tmp_path / "report-out")
    diag = report["cohorts"]["150"]["diagnostics"]
    assert diag["number_status"]["mismatch"] == 1
    assert diag["links_with_unchecked_grammar"] == 1
    assert diag["occurrences"] == 1
    assert report["cohorts"]["150"]["binding"]["eligible_acceptances_lost"] == 1
