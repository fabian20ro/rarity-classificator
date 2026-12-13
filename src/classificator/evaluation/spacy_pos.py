"""Local POS observations; no network, rarity scoring, or database access."""

import json
import re
from pathlib import Path

from .dataset import _read_csv, _write_csv, _sha256
from .d1_compatibility import _check_hashes, _save


def _category(t):
    pos, morph = t["pos"], t["morph"]
    if morph.get("Abbr") == "Yes":
        return "abbreviation"
    if pos in {"VERB", "AUX"}:
        return {
            "Fin": "finite_verb",
            "Inf": "infinitive",
            "Part": "verbal_participle",
            "Ger": "gerund",
            "Sup": "supine",
        }.get(morph.get("VerbForm"), "unclear")
    if pos == "DET":
        if morph.get("PronType") == "Art":
            return "article"
        if morph.get("PronType") in {"Dem", "Ind", "Int", "Rel", "Neg", "Tot", "Prs"}:
            return "pronominal_adjective"
        return "unclear"
    return {
        "NOUN": "noun",
        "PROPN": "proper_noun",
        "ADJ": "adjective",
        "PRON": "pronoun",
        "NUM": "numeral",
        "ADV": "adverb",
        "ADP": "preposition",
        "CCONJ": "conjunction",
        "SCONJ": "conjunction",
        "INTJ": "interjection",
    }.get(pos, "unclear")


def _observation(row, tokens):
    text, word = row["context"], row["word"]
    spans = [
        (m.start(), m.end()) for m in re.finditer(r"(?<!\w)" + re.escape(word) + r"(?!\w)", text)
    ]
    by_span = {(t["start"], t["end"]): t for t in tokens}
    matches = [
        dict(by_span[span], category=_category(by_span[span])) for span in spans if span in by_span
    ]
    categories = {t["category"] for t in matches}
    if not spans:
        prediction, alignment = "unclear", "missing_exact_span"
    elif len(matches) != len(spans):
        prediction, alignment = "unclear", "tokenization_mismatch"
    elif len(categories) != 1:
        prediction, alignment = "unclear", "multiple_categories"
    else:
        prediction = next(iter(categories))
        alignment = "unique" if len(matches) == 1 else "repeated_same_category"
    return dict(
        context_id=row["context_id"],
        word_id=row["word_id"],
        word=word,
        prediction=prediction,
        alignment=alignment,
        occurrences_json=json.dumps(matches, ensure_ascii=False),
    )


def _contexts(path):
    rows = _read_csv(path, {"context_id", "word_id", "word", "context"})
    if not rows or len({r["context_id"] for r in rows}) != len(rows):
        raise ValueError("Empty/duplicate context grid")
    for r in rows:
        if (
            not re.fullmatch(r"[a-zA-Z0-9_-]+", r["context_id"])
            or not r["word"]
            or not r["context"]
            or int(r["word_id"]) <= 0
        ):
            raise ValueError("Invalid context identity")
    return sorted(rows, key=lambda r: r["context_id"])


def _validate_tokens(text, tokens):
    end = 0
    for t in tokens:
        if not isinstance(t, dict) or set(t) != {
            "text",
            "start",
            "end",
            "pos",
            "tag",
            "morph",
            "dep",
            "lemma",
        }:
            raise ValueError("Invalid native token schema")
        if (
            type(t["start"]) is not int
            or type(t["end"]) is not int
            or not end <= t["start"] < t["end"] <= len(text)
            or text[t["start"] : t["end"]] != t["text"]
            or text[end : t["start"]].strip()
            or not isinstance(t["morph"], dict)
            or any(not isinstance(v, str) for v in t["morph"].values())
            or any(not isinstance(t[k], str) for k in ["pos", "tag", "dep", "lemma"])
        ):
            raise ValueError("Invalid native token offsets/attributes")
        end = t["end"]
    if text[end:].strip():
        raise ValueError("Incomplete native tokens")


def collect_pos_csv(contexts_csv, output_dir, *, tagger, model):
    """Sequential context-only tagger, durable receipts, deterministic offline resume."""
    source, out = Path(contexts_csv), Path(output_dir)
    hashes = {str(source.resolve()): _sha256(source)}
    inputs = _contexts(source)
    protocol = dict(
        schema="spacy-pos-v1",
        inputs=hashes,
        model=model,
        implementation_sha256=_sha256(Path(__file__)),
    )
    out.mkdir(parents=True, exist_ok=True)
    protocol_path = out / "protocol.json"
    if protocol_path.exists() and json.loads(protocol_path.read_text()) != protocol:
        raise ValueError("Input/model/implementation changed")
    if (out / "manifest.json").exists():
        saved = json.loads((out / "manifest.json").read_text())
        _check_hashes({str(out / p): sha for p, sha in saved["artifacts"].items()})
    _save(protocol_path, protocol)
    records = out / "records"
    records.mkdir(exist_ok=True)
    if any(json.loads(p.read_text()).get("status") != "ok" for p in records.glob("*.json")):
        raise ValueError("Previous failed/interrupted receipt; use a new output directory")
    if {p.stem for p in records.glob("*.json")} - {r["context_id"] for r in inputs}:
        raise ValueError("Unexpected context receipt")
    rows = []
    for r in inputs:
        state = {k: r[k] for k in ["context_id", "word_id", "word", "context"]}
        path = records / (r["context_id"] + ".json")
        if path.exists():
            receipt = json.loads(path.read_text())
            if receipt["state"] != state:
                raise ValueError("Receipt input changed")
            tokens = receipt["tokens"]
        else:
            receipt = dict(state=state, status="started")
            _save(path, receipt)
            try:
                tokens = tagger(r["context"])
                _validate_tokens(r["context"], tokens)
            except Exception as error:
                _save(path, dict(receipt, status="failed", error=type(error).__name__))
                raise
            _save(path, dict(receipt, status="ok", tokens=tokens))
        _validate_tokens(r["context"], tokens)
        rows.append(_observation(r, tokens))
    _check_hashes(hashes)
    _write_csv(out / "predictions.csv", list(rows[0]), rows)
    manifest = dict(
        **protocol,
        count=len(rows),
        artifacts={
            str(p.relative_to(out)): _sha256(p)
            for p in [out / "predictions.csv", protocol_path, *sorted(records.glob("*.json"))]
        },
    )
    _save(out / "manifest.json", manifest)
    return manifest


def compare_pos_csv(contexts_csv, run_dir, d1_comparison_csv, lexical_csv, output_dir):
    """Saved POS observations + frozen D1 control -> paired development diagnostics."""
    from collections import Counter
    from tempfile import TemporaryDirectory
    from .d1_observed_pos import _categories, classify_pos_csv, QUESTION
    from .d1_context_axes import aggregate_axes
    from .d1_compatibility import compatibility_metrics, LABELS

    source, run, prior, lex, out = map(
        Path, [contexts_csv, run_dir, d1_comparison_csv, lexical_csv, output_dir]
    )
    if out.exists():
        raise FileExistsError(out)
    hashes = {str(p.resolve()): _sha256(p) for p in [source, prior, lex, run / "manifest.json"]}
    control_report = prior.with_name("report.json")
    hashes[str(control_report.resolve())] = _sha256(control_report)
    bound = json.loads(control_report.read_text())
    if bound.get("schema") != "observed-pos-category-v1":
        raise ValueError("Control source report schema differs")
    for path in [source, lex]:
        expected = [sha for name, sha in bound["inputs"].items() if Path(name).name == path.name]
        if expected != [hashes[str(path.resolve())]]:
            raise ValueError("Control source hash differs despite matching context IDs")
    manifest = json.loads((run / "manifest.json").read_text())
    if manifest["inputs"] != {str(source.resolve()): hashes[str(source.resolve())]}:
        raise ValueError("Context source changed")
    hashes.update({str(run / p): sha for p, sha in manifest["artifacts"].items()})
    _check_hashes(hashes)
    inputs = {r["context_id"]: r for r in _contexts(source)}
    predictions = _read_csv(
        run / "predictions.csv", {"context_id", "word_id", "word", "prediction"}
    )
    control = _read_csv(
        prior,
        {
            "context_id",
            "word_id",
            "word",
            "cohort",
            "reference",
            "observed_pos",
            "prediction",
            "spelling_prediction",
            "sense_prediction",
            "lexical_sha256",
        },
    )
    for rows in [predictions, control]:
        if len(rows) != len(inputs) or {r["context_id"] for r in rows} != set(inputs):
            raise ValueError("Context grids differ")
        for r in rows:
            expected = inputs[r["context_id"]]
            if any(r[k] != expected[k] for k in ["word_id", "word"]):
                raise ValueError("Context identity differs")
    for r in predictions:
        receipt = json.loads((run / "records" / (r["context_id"] + ".json")).read_text())
        expected = inputs[r["context_id"]]
        if receipt["status"] != "ok" or receipt["state"] != {
            k: expected[k] for k in ["context_id", "word_id", "word", "context"]
        }:
            raise ValueError("Receipt input changed")
        _validate_tokens(expected["context"], receipt["tokens"])
        if _observation(expected, receipt["tokens"]) != r:
            raise ValueError("Native token projection differs")
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent, prefix=".spacy-pos-") as tmp:
        stage = Path(tmp) / "result"
        stage.mkdir()
        classified = classify_pos_csv(run / "predictions.csv", lex, stage / "categories.csv")
        d1_native = [
            dict(
                context_id=r["context_id"],
                word_id=r["word_id"],
                word=r["word"],
                prediction=r["observed_pos"],
            )
            for r in control
        ]
        _write_csv(stage / "d1-native.csv", list(d1_native[0]), d1_native)
        d1_classified = {
            r["context_id"]: r
            for r in classify_pos_csv(stage / "d1-native.csv", lex, stage / "d1-categories.csv")
        }
        by_id = {r["context_id"]: r for r in classified}
        observations = {r["context_id"]: r for r in predictions}
        rows = []
        for old in control:
            cid = old["context_id"]
            new, context = by_id[cid], inputs[cid]
            reference = {
                "eligible": "compatible",
                "rejected": "incompatible",
                "unresolved": "unclear",
            }.get(context["decision"])
            if (
                old["cohort"] not in {"150", "50"}
                or old["reference"] != reference
                or old["observed_pos"] not in QUESTION["criteria"]
                or any(
                    old[k] not in LABELS
                    for k in ["prediction", "spelling_prediction", "sense_prediction"]
                )
                or old["lexical_sha256"] != new["lexical_sha256"]
            ):
                raise ValueError("Control reference/category/lexical provenance differs")
            expected_control = aggregate_axes(
                dict(
                    spelling=old["spelling_prediction"],
                    pos=d1_classified[cid]["category_compatibility"],
                    sense=old["sense_prediction"],
                )
            )
            if old["prediction"] != expected_control:
                raise ValueError("Control decision inconsistent with saved axes")
            ref = _categories([context["observed_pos"]]) if context["observed_pos"] else None
            clear = bool(
                ref
                and len(ref["categories"]) == 1
                and not any(ref[k] for k in ["uncertain", "mixed", "generic_verb"])
            )
            target = ref["categories"][0] if clear else ""
            prediction = aggregate_axes(
                dict(
                    spelling=old["spelling_prediction"],
                    pos=new["category_compatibility"],
                    sense=old["sense_prediction"],
                )
            )
            rows.append(
                dict(
                    **new,
                    cohort=old["cohort"],
                    reference=reference,
                    d1_observed_pos=old["observed_pos"],
                    d1_prediction=old["prediction"],
                    spelling_prediction=old["spelling_prediction"],
                    sense_prediction=old["sense_prediction"],
                    prediction=prediction,
                    audit_observed_pos=context["observed_pos"],
                    reference_category=target,
                    alignment=observations[cid]["alignment"],
                    occurrences_json=observations[cid]["occurrences_json"],
                )
            )

        def summary(group):
            refs = [r for r in group if r["reference_category"]]

            def correct(r, key):
                return r[key] == r["reference_category"]

            return dict(
                contexts=len(group),
                forms=len({r["word_id"] for r in group}),
                pos=dict(
                    support=len(refs),
                    spacy_matches=sum(correct(r, "observed_pos") for r in refs),
                    d1_matches=sum(correct(r, "d1_observed_pos") for r in refs),
                    noun_constant_matches=sum(r["reference_category"] == "noun" for r in refs),
                    corrected=sum(
                        correct(r, "observed_pos") and not correct(r, "d1_observed_pos")
                        for r in refs
                    ),
                    regressed=sum(
                        not correct(r, "observed_pos") and correct(r, "d1_observed_pos")
                        for r in refs
                    ),
                    confusions=dict(
                        Counter(r["reference_category"] + "->" + r["observed_pos"] for r in refs)
                    ),
                    references=dict(Counter(r["reference_category"] for r in refs)),
                ),
                observed_categories=dict(Counter(r["observed_pos"] for r in group)),
                alignments=dict(Counter(r["alignment"] for r in group)),
                d1_candidate=compatibility_metrics(
                    [dict(r, prediction=r["d1_prediction"]) for r in group]
                ),
                spacy_pos_with_saved_d1_axes=compatibility_metrics(group),
                eligible_acceptances_gained=sum(
                    r["reference"] == "compatible"
                    and r["d1_prediction"] != "compatible"
                    and r["prediction"] == "compatible"
                    for r in group
                ),
                eligible_acceptances_lost=sum(
                    r["reference"] == "compatible"
                    and r["d1_prediction"] == "compatible"
                    and r["prediction"] != "compatible"
                    for r in group
                ),
                rejected_acceptances_added=sum(
                    r["reference"] == "incompatible"
                    and r["d1_prediction"] != "compatible"
                    and r["prediction"] == "compatible"
                    for r in group
                ),
                rejected_acceptances_removed=sum(
                    r["reference"] == "incompatible"
                    and r["d1_prediction"] == "compatible"
                    and r["prediction"] != "compatible"
                    for r in group
                ),
            )

        report = dict(
            schema="spacy-pos-comparison-v1",
            inputs=hashes,
            model=manifest["model"],
            reference="previous_assistant_audit_not_independent_human_gold",
            scope="POS category only; hybrid retains saved D1 spelling/sense; morphology not certified",
            promotion="none_development_diagnostic",
            all=summary(rows),
            cohorts={c: summary([r for r in rows if r["cohort"] == c]) for c in ["150", "50"]},
        )
        _check_hashes(hashes)
        _write_csv(stage / "comparison.csv", list(rows[0]), rows)
        _save(stage / "report.json", report)
        stage.rename(out)
    return report


class SpacyTagger:
    """Small external SDK adapter. One local pipeline invocation per context."""

    def __init__(self, pipeline):
        self.pipeline = pipeline

    def __call__(self, text):
        return [
            dict(
                text=t.text,
                start=t.idx,
                end=t.idx + len(t.text),
                pos=t.pos_,
                tag=t.tag_,
                morph=t.morph.to_dict(),
                dep=t.dep_,
                lemma=t.lemma_,
            )
            for t in self.pipeline(text)
        ]
