"""Extract a label-free projection from local frozen archives. Keep work files private."""

import csv
import hashlib
import json
from pathlib import Path
import sys
from collections import Counter

import spacy
from classificator.evaluation.dataset import _sha256, _write_csv
from classificator.evaluation.spacy_pos import collect_pos_csv, SpacyTagger
from classificator.evaluation.d1_observed_pos import classify_pos_csv
from classificator.evaluation.d1_documents import document_counts


def read(path):
    with path.open(newline="") as stream:
        yield from csv.DictReader(stream)


def prepare(root, work):
    work.mkdir(parents=True, exist_ok=True)
    signals = root / "independent-1000-2026-10-30/signals.csv"
    lexical = root / "evidence-repair-2026-10-31/new-corrected/evidence.csv"
    concordances = root / "fineweb-2026-10-26/source/concordances.csv"
    scores = root / "omni-1000-2026-11-07/campaign/probabilities.csv"
    paths = [signals, lexical, concordances, scores]
    hashes = {str(p.relative_to(root)): _sha256(p) for p in paths}
    forms = list(read(signals))
    ids = {r["word"]: r["form_id"] for r in forms}
    if len(forms) != 1000 or len(ids) != 1000 or len(set(ids.values())) != 1000:
        raise ValueError("Invalid frozen forms")
    contexts = []
    for r in read(concordances):
        if r["word"] in ids:
            raw = dict(word_id=ids[r["word"]], **r)
            cid = hashlib.sha256(
                json.dumps(raw, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
            ).hexdigest()
            contexts.append(
                dict(
                    context_id=cid,
                    word_id=raw["word_id"],
                    word=raw["word"],
                    document_sha256=r["sha256"],
                    context=r["context"],
                )
            )
    counts = Counter(c["word_id"] for c in contexts)
    if any(counts[r["form_id"]] != min(2, int(r["fineweb_documents"])) for r in forms):
        raise ValueError("Missing or unexpected archived contexts")
    source = work / "contexts.csv"
    _write_csv(source, list(contexts[0]), contexts)
    model = spacy.load("ro_core_news_sm")
    if (model.meta["version"], spacy.__version__) != ("3.7.0", "3.7.5"):
        raise ValueError("spaCy version mismatch")
    collect_pos_csv(
        source,
        work / "pos",
        tagger=SpacyTagger(model),
        model={"name": "ro_core_news_sm", "version": "3.7.0", "spacy": "3.7.5"},
    )
    native = work / "pos/predictions.csv"
    classified = classify_pos_csv(native, lexical, work / "classified.csv")
    observations = {r["context_id"]: r for r in read(native)}
    merged = [
        dict(
            **observations[r["context_id"]],
            observed_pos=r["observed_pos"],
            category_compatibility=r["category_compatibility"],
        )
        for r in classified
    ]
    comparison = work / "comparison.csv"
    _write_csv(comparison, list(merged[0]), merged)
    support = document_counts(source, comparison)
    score_rows = [r for r in read(scores) if r["primitive"] == "score"]
    by_id = {r["word_id"]: r for r in score_rows}
    if len(score_rows) != 1000 or {k: r["word"] for k, r in by_id.items()} != {
        v: k for k, v in ids.items()
    }:
        raise ValueError("Score coverage mismatch")
    rows = []
    for r in forms:
        wid = r["form_id"]
        rows.append(
            dict(
                word_id=wid,
                word=r["word"],
                wordfreq=r["wordfreq"],
                retained=counts[wid],
                documents=support.get(wid, ("", 0))[1],
                **{k: by_id[wid][k] for k in ("q1", "q2", "q3", "q4")},
            )
        )
    if hashes != {str(p.relative_to(root)): _sha256(p) for p in paths}:
        raise ValueError("Source changed")
    with (work / "features.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (work / "sources.json").write_text(json.dumps(hashes, indent=2) + "\n")


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
