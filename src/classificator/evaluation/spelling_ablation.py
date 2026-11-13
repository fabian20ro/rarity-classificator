"""Compare saved D1 and Luna senses under two spelling checks with fixed spaCy POS."""

import argparse
import json
from pathlib import Path
import unicodedata
from collections import defaultdict
from tempfile import TemporaryDirectory

from .d1_compatibility import LABELS, compatibility_metrics, _save

from .d1_context_axes import aggregate_axes
from .dataset import _read_csv, _write_csv, _sha256


def _exact_token(context, word, start, end):
    if not 0 <= start < end <= len(context):
        raise ValueError("Invalid occurrence offsets")
    adjacent = context[max(0, start - 1) : start] + context[end : end + 1]
    joins_word = any(
        c.isalnum() or c == "_" or unicodedata.category(c).startswith("M") for c in adjacent
    )
    return context[start:end] == word and not joins_word


SENSES = ("d1_sense", "luna_sense")
SPELLINGS = ("d1_spelling", "exact_spelling")


def _summary(rows, sense):
    result = {}
    for spelling in SPELLINGS:
        result[spelling] = compatibility_metrics(
            [dict(r, prediction=r[f"{spelling}_{sense}"]) for r in rows]
        )
    for transition, before, after in [("gained", False, True), ("lost", True, False)]:
        result[transition] = {
            label: sum(
                r["reference"] == label
                and (r[f"d1_spelling_{sense}"] == "compatible") == before
                and (r[f"exact_spelling_{sense}"] == "compatible") == after
                for r in rows
            )
            for label in LABELS
        }
    return result


def _by_context(path, fields):
    rows = _read_csv(path, {"context_id", *fields})
    index = {r["context_id"]: r for r in rows}
    if not rows or len(index) != len(rows):
        raise ValueError("Empty or duplicate context grid")
    return index


def simulate(saved, contexts_csv, pos_csv, output):
    proof = json.loads((saved / "replay-verification.json").read_text())["files"]
    hashes = {
        saved / name: proof[name] for name in ("comparison.csv", "occurrences.csv", "report.json")
    }
    manifest = json.loads((saved / "report.json").read_text())
    if manifest["schema"] != "codex-sense-comparison-v1":
        raise ValueError("Unexpected saved comparison schema")
    for path, name in [(contexts_csv, "contexts.csv"), (pos_csv, "comparison.csv")]:
        (digest,) = [h for original, h in manifest["inputs"].items() if Path(original).name == name]
        hashes[path] = digest
    if any(_sha256(path) != digest for path, digest in hashes.items()):
        raise ValueError("Saved comparison/source hash mismatch")
    contexts = _by_context(contexts_csv, {"word_id", "word", "context"})
    controls = _by_context(
        pos_csv,
        {"word_id", "word", "cohort", "reference", "category_compatibility", "spelling_prediction"},
    )
    comparisons = _by_context(
        saved / "comparison.csv",
        {
            "word_id",
            "word",
            "cohort",
            "reference",
            "normal_sense",
            "luna_sense",
            "normal_prediction",
            "luna_prediction",
            "occurrences",
            "pair_calls",
        },
    )
    occurrences = defaultdict(dict)
    for r in _read_csv(
        saved / "occurrences.csv", {"context_id", "occurrence_id", "candidate_count"}
    ):
        cid, offsets = r["occurrence_id"].rsplit(":", 1)
        start, end = map(int, offsets.split("-"))
        count = int(r["candidate_count"])
        if cid != r["context_id"] or (start, end) in occurrences[cid] or count < 0:
            raise ValueError("Invalid occurrence grid")
        occurrences[cid][start, end] = count
    if set(occurrences) != set(comparisons) or len(comparisons) != manifest["selected_contexts"]:
        raise ValueError("Context grid differs from saved comparison")
    rows = []
    for cid, row in comparisons.items():
        control = controls[cid]
        source = contexts[cid]
        if any(control[k] != row[k] for k in ("word_id", "word", "cohort", "reference")) or any(
            source[k] != row[k] for k in ("word_id", "word")
        ):
            raise ValueError("Source/control context identity differs")
        if row["cohort"] not in {"150", "50"} or row["reference"] not in LABELS:
            raise ValueError("Unexpected cohort/reference")
        spans = occurrences[cid]
        if len(spans) != int(row["occurrences"]) or sum(spans.values()) != int(row["pair_calls"]):
            raise ValueError("Incomplete occurrence/candidate grid")
        matches = [_exact_token(source["context"], row["word"], start, end) for start, end in spans]
        exact = all(matches)
        result = {
            k: row[k]
            for k in (
                "context_id",
                "word_id",
                "word",
                "cohort",
                "reference",
                "pair_calls",
                "occurrences",
            )
        }
        result.update(
            d1_spelling=control["spelling_prediction"],
            exact_spelling="compatible" if exact else "incompatible",
            pos=control["category_compatibility"],
            d1_sense=row["normal_sense"],
            luna_sense=row["luna_sense"],
        )
        for sense in SENSES:
            for spelling in SPELLINGS:
                result[f"{spelling}_{sense}"] = aggregate_axes(
                    dict(spelling=result[spelling], pos=result["pos"], sense=result[sense])
                )
        if (
            result["d1_spelling_d1_sense"] != row["normal_prediction"]
            or result["d1_spelling_luna_sense"] != row["luna_prediction"]
        ):
            raise ValueError("Saved control prediction differs")
        rows.append(result)
    cohorts = {}
    for cohort in ["150", "50"]:
        own = [r for r in rows if r["cohort"] == cohort]
        groups = {
            "all": own,
            "with_senses": [r for r in own if int(r["pair_calls"])],
            "without_senses": [r for r in own if not int(r["pair_calls"])],
        }
        cohorts[cohort] = {
            name: {sense: _summary(group, sense) for sense in SENSES}
            for name, group in groups.items()
        }
    report = dict(
        schema="spelling-ablation-v1",
        cohorts=cohorts,
        inputs={str(path.resolve()): digest for path, digest in hashes.items()},
        contexts=len(rows),
        occurrences=sum(int(r["occurrences"]) for r in rows),
        pairs=sum(int(r["pair_calls"]) for r in rows),
    )
    if (
        report["occurrences"] != manifest["selected_occurrences"]
        or report["pairs"] != manifest["pairs"]
    ):
        raise ValueError("Saved occurrence/pair totals differ")
    if output.exists():
        raise FileExistsError(output)
    with TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp) / "report"
        stage.mkdir()
        _write_csv(stage / "comparison.csv", list(rows[0]), rows)
        _save(stage / "report.json", report)
        stage.rename(output)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["saved", "contexts_csv", "pos_csv", "output"]:
        parser.add_argument(name, type=Path)
    simulate(**vars(parser.parse_args()))
