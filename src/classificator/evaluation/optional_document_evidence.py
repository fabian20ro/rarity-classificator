"""Attach saved same-sense evidence to usage CSVs at export time."""

from collections import defaultdict
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .dataset import _read_csv, _sha256
from .document_confirmation import simulate
from .occurrence_evidence import _digest


def annotate(saved, pos_csv, context_csv, contexts, forms, coverage, lexical):
    # Reuse the frozen-pair simulation with the exact CSV the exporter just built.
    with TemporaryDirectory(dir=context_csv.parent) as scratch:
        replay = Path(scratch) / "confirmation"
        report = simulate(saved, context_csv, pos_csv, replay)
        selected = {
            r["context_id"]: r for r in _read_csv(replay / "comparison.csv", {"context_id"})
        }
        witnesses = defaultdict(list)
        for link in _read_csv(replay / "witnesses.csv", {"context_id", "model", "sense_sha256"}):
            cid = link.pop("context_id")
            witnesses[cid].append(link)
    source_docs = defaultdict(set)
    selected_docs = defaultdict(set)
    form_cohorts = {r["word_id"]: r["cohort"] for r in forms}
    sense_ids = {wid: {_digest(s) for s in data["senses"]} for wid, data in lexical.items()}
    for ctx in contexts:
        wid = ctx["word_id"]
        source_docs[wid].add(ctx["document_sha256"])
        if ctx["context_id"] in selected:
            if selected[ctx["context_id"]]["cohort"] != form_cohorts[wid]:
                raise ValueError("Confirmation cohort differs from exported form")
            selected_docs[wid].add(ctx["document_sha256"])

        cid = ctx["context_id"]
        links = sorted(witnesses[cid], key=lambda w: tuple(w.values()))
        if any(w["sense_sha256"] not in sense_ids[int(wid)] for w in links):
            raise ValueError("Confirmation sense missing from exported lexicon")
        ctx["document_witnesses_json"] = json.dumps(links, separators=(",", ":"))
        for model in ("d1", "luna"):
            row = selected.get(cid)
            if row is None or not int(row["pair_calls"]):
                status = "not_evaluated"
            elif row[f"exact_spelling_{model}_sense"] != "compatible":
                status = "not_accepted"
            elif row[f"{model}_after"] == "compatible":
                status = "confirmed"
            elif any(link["model"] == model for link in links):
                status = "partial"
            else:
                status = "unconfirmed"
            ctx[model + "_confirmation"] = status
    for form in forms:
        wid = form["word_id"]
        source = len(source_docs[wid])
        chosen = len(selected_docs[wid])
        form.update(
            source_documents=source,
            source_single_document=source == 1,
            selected_documents=chosen,
            selected_single_document=chosen == 1,
        )
    for cohort, stats in coverage["cohorts"].items():
        group = [r for r in forms if cohort == "all" or r["cohort"] == cohort]
        stats.update(
            source_single_document_forms=sum(r["source_single_document"] for r in group),
            selected_single_document_forms=sum(r["selected_single_document"] for r in group),
        )
    inputs = {p: h for p, h in report["inputs"].items() if Path(p) != context_csv.resolve()}
    proof = Path(saved) / "replay-verification.json"
    inputs[str(proof.resolve())] = _sha256(proof)
    return inputs
