"""Regenerate compact morphology inputs or replay the frozen audit."""

import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.definite_nouns import compare, project_contexts
from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.dataset import _sha256, _vocabulary, _lexeme
from classificator.evaluation.judge_comparison import _indexed

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
A = ROOT / "2026-12-15-ambiguity/results/flags.csv"
B = ROOT / "2026-12-15-ambiguity-149/results/flags.csv"
POS = ROOT / "2026-11-09-spacy-pos/comparison.csv"
CONTEXTS = HERE / "inputs/contexts.csv"
VOCAB = HERE / "inputs/nouns.csv"
HASHES = {
    A: "9737e5303ce46f31bab818e48905e52cd45e1c8131604e6810bf44854eb08a31",
    B: "a66f10522638682230134f7fbf03be1484ac6053abbfa6603845a6852eedcbf3",
}


def check(paths):
    for path, digest in paths.items():
        if _sha256(path) != digest:
            raise ValueError(f"Changed input {path.name}")


def write(path, rows):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def targets():
    fields = {"word", "cohort", "pos_conflicts"}
    rated = _indexed(A, fields | {"spelling", "delta", "narrow"})
    independent = _indexed(B, fields | {"flag"})
    shared = {k for k, r in rated.items() if r["cohort"] == "50"}
    if shared != rated.keys() & independent.keys() or shared != {
        k for k, r in independent.items() if r["cohort"] == "reviewed"
    }:
        raise ValueError("Invalid cohort overlap")
    rows = []
    for wid, r in (independent | rated).items():
        if wid in rated:
            flag = int(r["spelling"] == "1" and int(r["pos_conflicts"]) > 0)
            if flag != int(r["narrow"]) or (
                wid in shared
                and any(r[k] != independent[wid][k] for k in ("word", "pos_conflicts"))
            ):
                raise ValueError("Frozen screen mismatch")
        else:
            flag = int(r["flag"])
        rows.append(
            dict(
                word_id=wid,
                word=r["word"],
                cohort=r["cohort"],
                delta=r.get("delta", ""),
                flag=flag,
                pos_conflicts=r["pos_conflicts"],
            )
        )
    return rows


def extract(vocabulary, pos, output):
    paths = {
        **HASHES,
        POS: "6a6dae9c9f1e281ae5431507e615f54b6ebb221a9c98bc7264cbf273552c34be",
        vocabulary: "3bace080fd7d8297effa6e7d8941ba7bb71be1bcaaa2c519dabad9e91b09780b",
        pos: "47ef16d0a71f8344016bd58cab263b09cf659ee9b1f1a6f179b4d92e0efa85aa",
    }
    check(paths)
    forms = targets()
    contexts = []
    for path, unlabelled in [(POS, False), (pos, True)]:
        ids = {r["word_id"] for r in forms if (r["cohort"] == "unlabelled") == unlabelled}
        contexts.extend(project_contexts(path, ids))
    lemmas = {lemma for c in contexts for lemma in json.loads(c["lemmas"])}
    nouns = [
        r for r in _vocabulary(vocabulary) if r["type"] == "N" and _lexeme(r["word"]) in lemmas
    ]
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "inputs"
        stage.mkdir()
        write(stage / "contexts.csv", contexts)
        write(stage / "nouns.csv", nouns)
        check(paths)
        _rename_exclusive(stage, output)


def replay(output):
    paths = {
        **HASHES,
        CONTEXTS: "5fea6e0ce65aa48002dcce06888001a61d2fb67e74fd900e48a87999495155e7",
        VOCAB: "a36ae351a4a22dc8cd5ed1cc90b34c49b1f6a4310690cf319d3abeefbf6dad08",
    }
    check(paths)
    with TemporaryDirectory(dir=output.parent) as tmp:
        forms = Path(tmp) / "forms.csv"
        write(forms, targets())
        rows, report = compare(forms, CONTEXTS, VOCAB)
        stage = Path(tmp) / "results"
        stage.mkdir()
        write(stage / "flags.csv", rows)
        (stage / "report.json").write_text(json.dumps(report, indent=2) + "\n")
        check(paths)
        _rename_exclusive(stage, output)


if __name__ == "__main__":
    if len(sys.argv) == 4:
        extract(*map(Path, sys.argv[1:]))
    else:
        replay(Path(sys.argv[1]))
