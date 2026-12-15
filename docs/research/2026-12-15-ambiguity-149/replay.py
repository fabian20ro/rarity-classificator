"""Extract archived evidence locally or replay the compact screen."""

import csv
import json
from collections import defaultdict
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.ambiguity import coverage_screen, spelling_counts
from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.dataset import _sha256, _read_csv
from classificator.evaluation.judge_comparison import _indexed

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "2026-12-14-d1-coverage/results/coverage.csv"
CONTROL = HERE.parent / "2026-12-15-ambiguity/results/flags.csv"
EVIDENCE = HERE / "evidence.csv"
HASHES = {
    SOURCE: "206ef80f81c088605d7aa58e87065d8e2ba7b8b8a1a9dcfd383e21f2cba1c48f",
    CONTROL: "9737e5303ce46f31bab818e48905e52cd45e1c8131604e6810bf44854eb08a31",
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


def extract(root, pos, output):
    from wordfreq import get_frequency_dict

    inventory = root / "fineweb-2026-10-26/source/vocabulary.csv"
    judges = root / "omni-1000-2026-11-07/comparison/comparison.csv"
    paths = {
        **HASHES,
        inventory: "3bace080fd7d8297effa6e7d8941ba7bb71be1bcaaa2c519dabad9e91b09780b",
        judges: "eb66d8ba71c57de898fe65449dbf607ff6f15590d2a95f36dd138ae4ff9dbff6",
        pos: "47ef16d0a71f8344016bd58cab263b09cf659ee9b1f1a6f179b4d92e0efa85aa",
    }
    check(paths)
    scores = _indexed(SOURCE, {"word", "baseline", "wordfreq", "retained"})
    saved = _indexed(judges, {"word", "baseline", "gpt", "human", "qwen"})
    words = _read_csv(inventory, {"word"})
    freq = get_frequency_dict("ro", "best")
    counts = spelling_counts(SOURCE, (r["word"] for r in words), freq)
    groups = defaultdict(list)
    definite = defaultdict(int)
    for c in _read_csv(
        pos, {"word_id", "word", "category_compatibility", "observed_pos", "occurrences_json"}
    ):
        if c["word"] != scores[c["word_id"]]["word"]:
            raise ValueError("POS identity mismatch")
        if c["observed_pos"] == "noun" and c["category_compatibility"] == "incompatible":
            occurrences = json.loads(c["occurrences_json"])
            if occurrences and all(t["morph"].get("Definite") == "Def" for t in occurrences):
                definite[c["word_id"]] += 1
        groups[c["word_id"]].append(c["category_compatibility"])
    rows = []
    for wid, r in scores.items():
        if not float(r["wordfreq"] or 0):
            continue
        j = saved[wid]
        group = groups[wid]
        if (
            len(group) != int(r["retained"])
            or any(j[k] != r[k] for k in ("word", "baseline"))
            or freq.get(r["word"]) != float(r["wordfreq"])
        ):
            raise ValueError(f"Archive mismatch {wid}")
        rows.append(
            dict(
                word_id=wid,
                word=r["word"],
                inventory=counts[wid][0],
                wordfreq_alt=counts[wid][1],
                pos_conflicts=group.count("incompatible"),
                definite_noun_conflicts=definite[wid],
                pos_unclear=group.count("unclear"),
                gpt=j["gpt"],
                qwen=j["qwen"],
                human=j["human"],
            )
        )
    check(paths)
    write(output, rows)


def replay(output):
    paths = {**HASHES, EVIDENCE: "21d7d08643719137939f089366b2e6cd4a8bcd961adcaaf9d6017ccfcb959755"}
    check(paths)
    rows, report = coverage_screen(SOURCE, EVIDENCE)
    controls = _indexed(CONTROL, {"word", "cohort", "narrow", "delta"})
    reviewed = {k: r for k, r in controls.items() if r["cohort"] == "50"}
    if {r["word_id"] for r in rows if r["cohort"] == "reviewed"} != reviewed.keys():
        raise ValueError("Reviewed cohort mismatch")
    for r in rows:
        if r["cohort"] == "reviewed":
            old = reviewed[r["word_id"]]
            if (
                r["word"] != old["word"]
                or r["flag"] != int(old["narrow"])
                or r["baseline"] - int(r["human"]) != int(old["delta"])
            ):
                raise ValueError("Reviewed result mismatch")
    with TemporaryDirectory(dir=output.parent) as tmp:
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
