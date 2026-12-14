"""Offline confirmation of D1 4→3 proposals from frozen FineWeb and spaCy artifacts."""

from collections import defaultdict
import json
import re

from . import d1_reporting as reporting
from .judge_comparison import _indexed
from .dataset import _read_csv


def document_counts(documents, comparison):
    docs = {}
    for r in _read_csv(documents, {"context_id", "word_id", "word", "document_sha256"}):
        cid = r["context_id"]
        if cid in docs or not all(
            re.fullmatch("[a-f0-9]{64}", v) for v in (cid, r["document_sha256"])
        ):
            raise ValueError("Invalid or duplicate document mapping")
        docs[cid] = r
    support = defaultdict(set)
    counts = {}
    for row in _read_csv(
        comparison,
        {
            "context_id",
            "word_id",
            "word",
            "observed_pos",
            "category_compatibility",
            "alignment",
            "occurrences_json",
        },
    ):
        doc = docs.pop(row["context_id"], None)
        wid, word, pos = row["word_id"], row["word"], row["observed_pos"]
        if (
            not doc
            or doc["word_id"] != wid
            or doc["word"] != word
            or counts.setdefault(wid, (word, 0))[0] != word
        ):
            raise ValueError("Context identity mismatch")
        if (
            row["category_compatibility"] == "compatible"
            and row["alignment"] in {"unique", "repeated_same_category"}
            and any(
                t["text"] == word and t["category"] == pos
                for t in json.loads(row["occurrences_json"])
            )
        ):
            witnesses = support[wid, pos]
            witnesses.add(doc["document_sha256"])
            counts[wid] = (word, max(counts[wid][1], len(witnesses)))
    if docs:
        raise ValueError("Missing POS rows")
    return counts


def compare_documents(source, documents, comparison):
    counts = document_counts(documents, comparison)
    fields = {"word", "cohort", "wordfreq", "human_level", "baseline", "distribution"}
    saved = _indexed(source, fields)
    if counts.keys() - saved.keys():
        raise ValueError("Unexpected document target")
    rows = []
    for wid, r in saved.items():
        word, n = counts.get(wid, (r["word"], 0))
        if (
            word != r["word"]
            or r["cohort"] not in {"150", "50"}
            or any(
                r[k] not in {"1", "2", "3", "4", "5"}
                for k in ("baseline", "distribution", "human_level")
            )
        ):
            raise ValueError("Invalid prediction identity, cohort or level")
        base = int(r["baseline"])
        rows.append(
            dict(
                word_id=wid,
                word=word,
                cohort=r["cohort"],
                wordfreq=r["wordfreq"],
                human_level=r["human_level"],
                documents=n,
                **document_rules(base, int(r["distribution"]), n),
            )
        )
    report = {}
    for cohort in ("150", "50"):
        groups = reporting.subsets([r for r in rows if r["cohort"] == cohort])
        report[cohort] = reporting.metrics(
            groups, ["baseline", "signal", "one_document", "confirmed", "documents_only"]
        )
    return rows, report


def document_rules(base, distribution, n):
    signal = 3 if base == 4 and distribution == 3 else base
    return dict(
        baseline=base,
        signal=signal,
        documents_only=3 if base == 4 and n >= 2 else base,
        one_document=signal if n else base,
        confirmed=signal if n >= 2 else base,
    )
