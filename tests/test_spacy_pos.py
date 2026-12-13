import json

from tests.test_exact_form import write_csv
from tests.test_usage_evidence import read


def token(text, start, pos="NOUN", morph=None):
    return dict(
        text=text,
        start=start,
        end=start + len(text),
        pos=pos,
        tag="fixture",
        morph=morph or {},
        dep="ROOT",
        lemma=text,
    )


def contexts(path, text="Fir de ață albă.", word="ață"):
    write_csv(
        path,
        [
            dict(
                context_id="c1",
                word_id=1,
                word=word,
                context=text,
                observed_pos="AUDIT_NOT_INPUT",
                reason="SECRET",
            )
        ],
    )


def test_context_csv_to_exact_pos_keeps_offsets_and_hides_audit(tmp_path):
    from classificator.evaluation.spacy_pos import collect_pos_csv

    source = tmp_path / "contexts.csv"
    contexts(source)
    seen = []

    def tagger(text):
        seen.append(text)
        return [
            token("Fir", 0),
            token("de", 4, "ADP"),
            token("ață", 7),
            token("albă", 11, "ADJ"),
            token(".", 15, "PUNCT"),
        ]

    result = collect_pos_csv(source, tmp_path / "run", tagger=tagger, model={"name": "fixture"})
    assert seen == ["Fir de ață albă."]
    row = read(tmp_path / "run/predictions.csv")[0]
    assert row["prediction"] == "noun"
    assert json.loads(row["occurrences_json"])[0]["start"] == 7
    assert result["count"] == 1


import pytest


@pytest.mark.parametrize(
    "pos,morph,expected",
    [
        ("NOUN", {}, "noun"),
        ("PROPN", {}, "proper_noun"),
        ("ADJ", {"VerbForm": "Part"}, "adjective"),
        ("PRON", {}, "pronoun"),
        ("DET", {"PronType": "Art"}, "article"),
        ("DET", {"PronType": "Dem"}, "pronominal_adjective"),
        ("DET", {}, "unclear"),
        ("NUM", {}, "numeral"),
        ("VERB", {"VerbForm": "Fin"}, "finite_verb"),
        ("AUX", {"VerbForm": "Inf"}, "infinitive"),
        ("VERB", {"VerbForm": "Part"}, "verbal_participle"),
        ("VERB", {"VerbForm": "Ger"}, "gerund"),
        ("VERB", {"VerbForm": "Sup"}, "supine"),
        ("VERB", {}, "unclear"),
        ("ADV", {}, "adverb"),
        ("ADP", {}, "preposition"),
        ("CCONJ", {}, "conjunction"),
        ("SCONJ", {}, "conjunction"),
        ("INTJ", {}, "interjection"),
        ("NOUN", {"Abbr": "Yes"}, "abbreviation"),
        ("X", {}, "unclear"),
        ("UNSUPPORTED", {}, "unclear"),
    ],
)
def test_native_pos_and_morphology_map_without_inventing_a_verb_form(
    tmp_path, pos, morph, expected
):
    from classificator.evaluation.spacy_pos import collect_pos_csv

    source = tmp_path / "contexts.csv"
    contexts(source, text="formă", word="formă")
    collect_pos_csv(
        source,
        tmp_path / "run",
        model={"name": "fixture"},
        tagger=lambda text: [token(text, 0, pos, morph)],
    )
    row = read(tmp_path / "run/predictions.csv")[0]
    assert row["prediction"] == expected
    assert json.loads(row["occurrences_json"])[0]["morph"] == morph


@pytest.mark.parametrize(
    "text,word,tokens,expected,reason",
    [
        ("ata ață", "ata", [token("ata", 0), token("ață", 4, "ADJ")], "noun", "unique"),
        ("atașat", "ata", [token("atașat", 0)], "unclear", "missing_exact_span"),
        ("ață", "ata", [token("ață", 0)], "unclear", "missing_exact_span"),
        (
            "tare tare",
            "tare",
            [token("tare", 0, "ADJ"), token("tare", 5, "ADV")],
            "unclear",
            "multiple_categories",
        ),
        (
            "tare tare",
            "tare",
            [token("tare", 0, "ADJ"), token("tare", 5, "ADJ")],
            "adjective",
            "repeated_same_category",
        ),
        ("ata", "ata", [token("at", 0), token("a", 2)], "unclear", "tokenization_mismatch"),
    ],
)
def test_target_alignment_never_repairs_diacritics_or_selects_first_ambiguous_use(
    tmp_path, text, word, tokens, expected, reason
):
    from classificator.evaluation.spacy_pos import collect_pos_csv

    source = tmp_path / "contexts.csv"
    contexts(source, text, word)
    collect_pos_csv(source, tmp_path / "run", tagger=lambda _: tokens, model={"name": "fixture"})
    row = read(tmp_path / "run/predictions.csv")[0]
    assert row["prediction"] == expected
    assert row["alignment"] == reason


def test_resume_uses_saved_tokens_and_rejects_changed_model_or_input(tmp_path):
    from classificator.evaluation.spacy_pos import collect_pos_csv

    source = tmp_path / "contexts.csv"
    contexts(source, "ac", "ac")
    out = tmp_path / "run"
    collect_pos_csv(source, out, tagger=lambda _: [token("ac", 0)], model={"name": "v1"})

    def no_call(_):
        raise AssertionError("Replay must not run inference")

    collect_pos_csv(source, out, tagger=no_call, model={"name": "v1"})
    with pytest.raises(ValueError, match="changed"):
        collect_pos_csv(source, out, tagger=no_call, model={"name": "v2"})
    contexts(source, "ac nou", "ac")
    with pytest.raises(ValueError, match="changed"):
        collect_pos_csv(source, out, tagger=no_call, model={"name": "v1"})


def test_tagger_exception_is_durable_failure_not_unclear(tmp_path):
    from classificator.evaluation.spacy_pos import collect_pos_csv

    source = tmp_path / "contexts.csv"
    contexts(source, "ac", "ac")

    def broken(_):
        raise OSError("tagger failure")

    with pytest.raises(OSError):
        collect_pos_csv(source, tmp_path / "run", tagger=broken, model={})
    assert not (tmp_path / "run/predictions.csv").exists()
    with pytest.raises(ValueError, match="failed"):
        collect_pos_csv(source, tmp_path / "run", tagger=lambda _: [], model={})


@pytest.mark.parametrize("defect", ["duplicate", "unsafe_id", "offset"])
def test_invalid_identity_or_token_offsets_fail_closed(tmp_path, defect):
    from classificator.evaluation.spacy_pos import collect_pos_csv

    source = tmp_path / "contexts.csv"
    contexts(source, "ac", "ac")
    rows = read(source)
    if defect == "duplicate":
        write_csv(source, rows * 2)
    if defect == "unsafe_id":
        rows[0]["context_id"] = "../outside"
        write_csv(source, rows)
    with pytest.raises(ValueError):
        collect_pos_csv(
            source,
            tmp_path / "run",
            model={},
            tagger=lambda _: [token("ac", 1 if defect == "offset" else 0)],
        )


def test_finished_run_rejects_tampered_receipts(tmp_path):
    from classificator.evaluation.spacy_pos import collect_pos_csv

    source = tmp_path / "contexts.csv"
    contexts(source, "ac", "ac")
    out = tmp_path / "run"
    collect_pos_csv(source, out, model={}, tagger=lambda _: [token("ac", 0)])
    path = out / "records/c1.json"
    receipt = json.loads(path.read_text())
    receipt["tokens"][0]["pos"] = "ADJ"
    path.write_text(json.dumps(receipt))
    with pytest.raises(ValueError, match="changed"):
        collect_pos_csv(source, out, model={}, tagger=lambda _: [])


def comparison_fixture(tmp_path):
    from classificator.evaluation.spacy_pos import collect_pos_csv
    from classificator.evaluation.d1_observed_pos import classify_pos_csv

    source, lex, prior = [tmp_path / n for n in ["contexts.csv", "lex.csv", "d1.csv"]]
    rows = [
        dict(
            context_id="c1",
            word_id=1,
            word="ac",
            context="ac",
            observed_pos="substantiv",
            decision="eligible",
        ),
        dict(
            context_id="c2",
            word_id=2,
            word="tare",
            context="tare",
            observed_pos="adverb",
            decision="eligible",
        ),
    ]
    write_csv(source, rows)
    write_csv(
        lex,
        [
            dict(
                word_id=r["word_id"],
                word=r["word"],
                evidence_json=json.dumps(
                    dict(
                        coverage="source_bounded_not_exhaustive",
                        valid_pos=[r["observed_pos"]],
                        senses=[],
                    )
                ),
            )
            for r in rows
        ],
    )
    run = tmp_path / "run"
    collect_pos_csv(
        source, run, model={}, tagger=lambda s: [token(s, 0, "NOUN" if s == "ac" else "ADV")]
    )
    p = tmp_path / "d1-pred.csv"
    write_csv(
        p,
        [
            dict(
                context_id=r["context_id"],
                word_id=r["word_id"],
                word=r["word"],
                prediction="adjective" if r["word"] == "ac" else "adverb",
            )
            for r in rows
        ],
    )
    old = classify_pos_csv(p, lex, tmp_path / "d1-categories.csv")
    for r, c in zip(old, ["150", "50"]):
        r.update(
            cohort=c,
            reference="compatible",
            spelling_prediction="compatible",
            sense_prediction="compatible",
            prediction=r["category_compatibility"],
        )
    write_csv(prior, old)
    from classificator.evaluation.dataset import _sha256

    (prior.parent / "report.json").write_text(
        json.dumps(
            dict(
                schema="observed-pos-category-v1",
                inputs={str(p.resolve()): _sha256(p) for p in [source, lex]},
            )
        )
    )
    return source, run, prior, lex


def test_paired_report_keeps_cohorts_and_direct_pos_separate_from_acceptance(tmp_path):
    from classificator.evaluation.spacy_pos import compare_pos_csv

    source, run, prior, lex = comparison_fixture(tmp_path)
    report = compare_pos_csv(source, run, prior, lex, tmp_path / "report")
    assert report["all"]["pos"]["support"] == 2
    assert report["all"]["pos"]["spacy_matches"] == 2
    assert report["all"]["pos"]["d1_matches"] == 1
    assert report["cohorts"]["150"]["pos"]["corrected"] == 1
    assert report["cohorts"]["50"]["pos"]["corrected"] == 0
    assert report["all"]["eligible_acceptances_gained"] == 1
    assert report["all"]["eligible_acceptances_lost"] == 0
    assert report["promotion"] == "none_development_diagnostic"


def test_comparison_rejects_a_control_decision_inconsistent_with_its_pos(tmp_path):
    from classificator.evaluation.spacy_pos import compare_pos_csv

    source, run, prior, lex = comparison_fixture(tmp_path)
    rows = read(prior)
    rows[0]["prediction"] = "compatible"
    write_csv(prior, rows)
    with pytest.raises(ValueError, match="Control"):
        compare_pos_csv(source, run, prior, lex, tmp_path / "report")


@pytest.mark.parametrize("defect", ["missing", "duplicate", "word", "cohort", "reference"])
def test_comparison_rejects_misaligned_control_grid(tmp_path, defect):
    from classificator.evaluation.spacy_pos import compare_pos_csv

    source, run, prior, lex = comparison_fixture(tmp_path)
    rows = read(prior)
    if defect == "missing":
        rows = rows[:1]
    elif defect == "duplicate":
        rows = [rows[0], rows[0]]
    else:
        rows[0][defect] = "invalid"
    write_csv(prior, rows)
    with pytest.raises(ValueError):
        compare_pos_csv(source, run, prior, lex, tmp_path / "report")
    assert not (tmp_path / "report").exists()


def test_source_mutation_during_tagging_blocks_publication(tmp_path):
    from classificator.evaluation.spacy_pos import collect_pos_csv

    source = tmp_path / "contexts.csv"
    contexts(source, "ac", "ac")

    def tagger(_):
        contexts(source, "nou", "ac")
        return [token("ac", 0)]

    with pytest.raises(ValueError, match="changed"):
        collect_pos_csv(source, tmp_path / "run", tagger=tagger, model={})
    assert not (tmp_path / "run/manifest.json").exists()


def test_offline_report_replay_is_identical(tmp_path):
    from classificator.evaluation.spacy_pos import compare_pos_csv

    source, run, prior, lex = comparison_fixture(tmp_path)
    for name in ["first", "replay"]:
        compare_pos_csv(source, run, prior, lex, tmp_path / name)
    for path in (tmp_path / "first").iterdir():
        assert path.read_bytes() == (tmp_path / "replay" / path.name).read_bytes()


def test_spacy_adapter_preserves_native_token_attributes_at_csv_boundary(tmp_path):
    from types import SimpleNamespace
    from classificator.evaluation.spacy_pos import collect_pos_csv, SpacyTagger

    source = tmp_path / "contexts.csv"
    contexts(source, "ac", "ac")

    def pipeline(text):
        assert text == "ac"
        return [
            SimpleNamespace(
                text="ac",
                idx=0,
                pos_="NOUN",
                tag_="Ncms-n",
                morph=SimpleNamespace(to_dict=lambda: {"Number": "Sing"}),
                dep_="ROOT",
                lemma_="ac",
            )
        ]

    collect_pos_csv(source, tmp_path / "run", tagger=SpacyTagger(pipeline), model={})
    row = read(tmp_path / "run/predictions.csv")[0]
    raw = json.loads(row["occurrences_json"])[0]
    assert row["prediction"] == "noun"
    assert raw["morph"] == {"Number": "Sing"}
    assert (raw["text"], raw["start"], raw["end"], raw["tag"]) == ("ac", 0, 2, "Ncms-n")


def test_control_context_hash_must_match_even_when_ids_and_words_stay_the_same(tmp_path):
    from classificator.evaluation.spacy_pos import collect_pos_csv, compare_pos_csv

    source, run, prior, lex = comparison_fixture(tmp_path)
    changed = read(source)
    changed[0]["context"] = "ac ac"
    write_csv(source, changed)
    new_run = tmp_path / "new-run"
    collect_pos_csv(
        source,
        new_run,
        model={},
        tagger=lambda text: (
            [token("ac", 0), token("ac", 3)] if text == "ac ac" else [token(text, 0, "ADV")]
        ),
    )
    with pytest.raises(ValueError, match="Control source"):
        compare_pos_csv(source, new_run, prior, lex, tmp_path / "report-out")
