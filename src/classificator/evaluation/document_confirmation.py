"""Simulate independent document support using frozen occurrence/sense judgments."""

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from .d1_compatibility import _save
from .dataset import _read_csv, _write_csv, _sha256
from .spelling_ablation import simulate as simulate_spelling, _by_context


def _bound_pairs(saved, rows):
    pair_hash = json.loads((saved / "replay-verification.json").read_text())["files"]["pairs.csv"]
    if _sha256(saved / "pairs.csv") != pair_hash:
        raise ValueError("Frozen pair hash mismatch")
    pairs = _read_csv(
        saved / "pairs.csv",
        {
            "context_id",
            "occurrence_id",
            "word",
            "word_id",
            "sense_index",
            "sense_sha256",
            "normal",
            "prediction",
        },
    )
    occurrences = _read_csv(
        saved / "occurrences.csv", {"context_id", "occurrence_id", "candidate_count"}
    )
    expected = {
        r["occurrence_id"]: (r["context_id"], int(r["candidate_count"])) for r in occurrences
    }
    seen = defaultdict(set)
    for pair in pairs:
        cid = pair["context_id"]
        oid = pair["occurrence_id"]
        if (
            oid not in expected
            or expected[oid][0] != cid
            or any(pair[k] != rows[cid][k] for k in ("word", "word_id"))
        ):
            raise ValueError("Pair does not belong to frozen occurrence/form")
        sense_index = int(pair["sense_index"])
        if (
            not 0 <= sense_index < expected[oid][1]
            or sense_index in seen[oid]
            or not re.fullmatch("[0-9a-f]{64}", pair["sense_sha256"])
        ):
            raise ValueError("Invalid or duplicate occurrence candidate")
        seen[oid].add(sense_index)
    if any(len(seen[oid]) != count for oid, (_, count) in expected.items()):
        raise ValueError("Incomplete occurrence candidates")
    return pairs, pair_hash


def _confirm(rows, pairs, model, column):
    witnesses = []
    supported = defaultdict(lambda: defaultdict(set))
    partners = defaultdict(set)
    for p in pairs:
        cid = p["context_id"]
        r = rows[cid]
        if r[f"exact_spelling_{model}_sense"] == "compatible" and p[column] == "supported":
            key = (r["cohort"], r["word_id"], r["word"], p["sense_sha256"])
            supported[cid][p["occurrence_id"]].add(key)
            partners[key].add((r["document_sha256"], cid, p["occurrence_id"]))
    for cid, r in rows.items():
        before = r[f"exact_spelling_{model}_sense"]
        result = before
        if before == "compatible":
            matched = set()
            for oid, keys in supported[cid].items():
                for key in sorted(keys):
                    for doc, other, other_oid in sorted(partners[key]):
                        if doc == r["document_sha256"]:
                            continue
                        matched.add(oid)
                        witnesses.append(
                            dict(
                                model=model,
                                context_id=cid,
                                occurrence_id=oid,
                                sense_sha256=key[-1],
                                other_document_sha256=doc,
                                other_context_id=other,
                                other_occurrence_id=other_oid,
                            )
                        )
            result = "compatible" if len(matched) == int(r["occurrences"]) else "unclear"
        r[model + "_after"] = result
    return witnesses


def simulate(saved, contexts_csv, pos_csv, output):
    with TemporaryDirectory(dir=output.parent) as temp:
        baseline = Path(temp) / "spelling"
        baseline_report = simulate_spelling(saved, contexts_csv, pos_csv, baseline)
        rows = _by_context(baseline / "comparison.csv", {"word", "cohort", "exact_spelling"})
    documents = _by_context(contexts_csv, {"document_sha256"})
    pairs, pair_hash = _bound_pairs(saved, rows)
    selected_docs = defaultdict(set)
    source_docs = defaultdict(set)
    for doc in documents.values():
        source_docs[doc["word_id"], doc["word"]].add(doc["document_sha256"])
    for cid, r in rows.items():
        r["document_sha256"] = documents[cid]["document_sha256"]
        if not re.fullmatch("[0-9a-f]{64}", r["document_sha256"]):
            raise ValueError("Invalid frozen document digest")
        r["source_documents"] = len(source_docs[r["word_id"], r["word"]])
        selected_docs[(r["cohort"], r["word_id"], r["word"])].add(r["document_sha256"])
    for r in rows.values():
        r["selected_documents"] = len(selected_docs[(r["cohort"], r["word_id"], r["word"])])
    witnesses = []
    for model, column in [("luna", "prediction"), ("d1", "normal")]:
        witnesses.extend(_confirm(rows, pairs, model, column))
    cohorts = {}
    for cohort in ("150", "50"):
        group = [r for r in rows.values() if r["cohort"] == cohort]
        summary = dict(
            contexts=len(group),
            forms=len({r["word_id"] for r in group}),
            forms_with_senses=len({r["word_id"] for r in group if int(r["pair_calls"])}),
            native_single_document_forms=len(
                {
                    r["word_id"]
                    for r in group
                    if int(r["pair_calls"]) and r["selected_documents"] == 1
                }
            ),
            source_single_document_forms=len(
                {r["word_id"] for r in group if r["source_documents"] == 1}
            ),
            single_document_forms=len(
                {r["word_id"] for r in group if r["selected_documents"] == 1}
            ),
        )
        for model in ("d1", "luna"):
            old = f"exact_spelling_{model}_sense"
            after = model + "_after"
            accepted = [r for r in group if r[old] == "compatible"]
            counts = {}
            for label, lost, retained in [
                ("compatible", "eligible_lost", "eligible_retained"),
                ("incompatible", "rejected_removed", "rejected_retained"),
                ("unclear", "unresolved_removed", "unresolved_retained"),
            ]:
                own = [r for r in accepted if r["reference"] == label]
                counts[lost] = sum(r[after] == "unclear" for r in own)
                counts[retained] = sum(r[after] == "compatible" for r in own)
            counts["eligible_lost_single_document"] = sum(
                r["reference"] == "compatible"
                and r[after] == "unclear"
                and r["selected_documents"] == 1
                for r in accepted
            )
            summary[model] = counts
        cohorts[cohort] = summary
    report = dict(
        schema="document-confirmation-v1",
        cohorts=cohorts,
        inputs=baseline_report["inputs"] | {str((saved / "pairs.csv").resolve()): pair_hash},
        pairs=len(pairs),
        occurrences=baseline_report["occurrences"],
        contexts=len(rows),
    )
    if output.exists():
        raise FileExistsError(output)
    with TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp) / "confirmation"
        stage.mkdir()
        _write_csv(stage / "comparison.csv", list(next(iter(rows.values()))), list(rows.values()))
        _write_csv(
            stage / "witnesses.csv",
            [
                "model",
                "context_id",
                "occurrence_id",
                "sense_sha256",
                "other_document_sha256",
                "other_context_id",
                "other_occurrence_id",
            ],
            witnesses,
        )
        _save(stage / "report.json", report)
        stage.rename(output)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("saved", "contexts_csv", "pos_csv", "output"):
        parser.add_argument(name, type=Path)
    simulate(**vars(parser.parse_args()))
