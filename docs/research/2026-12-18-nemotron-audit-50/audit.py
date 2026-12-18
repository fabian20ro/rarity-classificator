"""Bind a documentary review to the frozen snippets and exact prompt senses."""

from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.dataset import _sha256, _write_csv
from classificator.evaluation.d1_publication import _rename_exclusive

HERE = Path(__file__).resolve().parent
DOC = HERE.parent
runner = runpy.run_path(str(DOC / "2026-12-18-nemotron-strict-run/run.py"))
REASONS = {"noise", "mention", "name", "gap", "spelling", "unclear"}


def read(path):
    with path.open(newline="") as stream:
        yield from csv.DictReader(stream)


def resolve(label, positions):
    if label in REASONS:
        return ""
    if not label.isdecimal() or label not in positions or not positions[label]:
        raise ValueError(f"Unknown sense or disposition: {label}")
    return positions[label]


def classify(first, second):
    if first and second:
        return "same" if first == second else "different"
    return "one" if first or second else "none"


def audit(root, out):
    base = root / "nemotron-strict-2026-12-18"
    large = base / "simulation/large.csv"
    links = base / "final/links.csv"
    contexts = root / "fineweb-2026-10-26/source/concordances.csv"
    review = HERE / "review.csv"
    hashes = {
        large: json.loads((DOC / "2026-12-18-nemotron-simulation/report.json").read_text())[
            "large.csv"
        ],
        links: runner["FROZEN"]["sha256"]["links.csv"],
        contexts: "4bc58a2faa75d5be50fdd801676fcc22113a023e14162da241658216dfc34eb1",
        review: _sha256(review),
    }

    def check():
        for path, h in hashes.items():
            if _sha256(path) != h:
                raise ValueError(f"Changed input {path.name}")

    check()
    targets = {r["word"]: r for r in read(large) if r["defined"] == "1" and r["baseline"] == "4"}
    notes = list(read(review))
    if len(notes) != 50 or len(targets) != 50 or {r["word"] for r in notes} != targets.keys():
        raise ValueError("Incomplete review")
    grid = {r["word"]: r for r in runner["load_grid"](base / "final")}
    senses = defaultdict(dict)
    for r in read(links):
        w = r["word"]
        if w in targets and not r["excluded"] and r["pos"] == targets[w]["pos"]:
            if r["position"] in senses[w] or not json.loads(r["sources"]):
                raise ValueError("Invalid source link")
            senses[w][r["position"]] = r["sense_id"]
    snippets = {
        (r["word"], r["sha256"]): r["context"] for r in read(contexts) if r["word"] in targets
    }
    rows = []
    for note in notes:
        w = note["word"]
        t = targets[w]
        if (
            t["doc1"] == t["doc2"]
            or t["word_id"] != grid[w]["word_id"]
            or not note["rationale"].strip()
            or None in note
        ):
            raise ValueError("Invalid review row")
        result = dict(word_id=t["word_id"], word=w, pos=t["pos"], flags=t["flags"])
        for i in ("1", "2"):
            doc = t["doc" + i]
            label = note["doc" + i]
            result["document" + i] = doc
            result["sense" + i] = resolve(label, senses[w])
            result["reason" + i] = "match" if result["sense" + i] else label
            result["snippet" + i] = snippets[w, doc]
        result["support"] = classify(result["sense1"], result["sense2"])
        result["rationale"] = note["rationale"]
        rows.append(result)
    report = dict(review_sha256=hashes[review], upload_allowed=False)
    for group in ("all", "flagged", "unflagged"):
        selected = [r for r in rows if group == "all" or bool(r["flags"]) == (group == "flagged")]
        report[group] = dict(
            forms=len(selected),
            support=Counter(r["support"] for r in selected),
            contexts=Counter(r[k] for r in selected for k in ("reason1", "reason2")),
            words={
                k: sorted(r["word"] for r in selected if r["support"] == k)
                for k in ("same", "different", "one", "none")
            },
        )
    with TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp) / "review"
        stage.mkdir()
        _write_csv(stage / "audit.csv", list(rows[0]), rows)
        report["audit_sha256"] = _sha256(stage / "audit.csv")
        (stage / "report.json").write_text(
            json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
        )
        check()
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
