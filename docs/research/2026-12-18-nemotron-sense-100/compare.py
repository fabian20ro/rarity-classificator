"""Join only after collection. Public replay needs no private corpus."""

from collections import Counter
import csv
import json
import runpy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.dataset import _sha256
from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.d1_choice import decode_compatibility

HERE = Path(__file__).resolve().parent
write = runpy.run_path(str(HERE.parent / "2026-12-18-nemotron/replay.py"))["write"]
AUDIT = HERE.parent / "2026-12-18-nemotron-audit-50"
FROZEN = json.loads((AUDIT / "report.json").read_text())


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def project(work, audit, out):
    if _sha256(audit) != FROZEN["audit_sha256"]:
        raise ValueError("Changed document order")
    index = {(r["word"], r["document" + i]): i for r in read(audit) for i in ("1", "2")}
    rows = []
    for r in read(work / "predictions.csv"):
        key = r["word"], r.pop("document")
        r["slot"] = index.pop(key)
        rows.append(r)
    if index:
        raise ValueError("Incomplete records")
    write(out, rows)


def pair(a, b):
    if a.startswith("S") and b.startswith("S"):
        return "same" if a == b else "different"
    return "one" if a.startswith("S") or b.startswith("S") else "none"


def metrics(rows):
    matches = [r for r in rows if r["reference"].startswith("S")]
    return dict(
        n=len(rows),
        supported=len(matches),
        exact=sum(r["choice"] == r["reference"] for r in matches),
        accepted=sum(r["choice"].startswith("S") for r in matches),
        false_accept=sum(
            not r["reference"].startswith("S") and r["choice"].startswith("S") for r in rows
        ),
        rejected=sum(r["choice"] == "none_supported" for r in rows),
        unclear=sum(r["choice"] == "unclear" for r in rows),
    )


def compare(source, out):
    review = AUDIT / "review.csv"
    if (
        _sha256(review) != FROZEN["review_sha256"]
        or _sha256(source) != (HERE / "predictions.sha256").read_text().strip()
    ):
        raise ValueError("Changed comparison inputs")
    raw = read(source)
    pending = {(r["word"], r["slot"]): r for r in raw}
    if len(raw) != 100 or len(pending) != 100 or len({r["request"] for r in raw}) != 100:
        raise ValueError("Invalid grid")
    rows = []
    pairs = []
    for note in read(review):
        items = []
        for slot in ("1", "2"):
            r = pending.pop((note["word"], slot))
            probs = json.loads(r["probabilities"])
            labels = [f"S{i}" for i in range(1, len(probs) - 1)] + ["none_supported", "unclear"]
            raw_choice = max(probs, key=probs.get)
            decoded, _ = decode_compatibility(
                json.dumps(
                    dict(
                        answers=dict(
                            compatibility=dict(
                                type="choice", choice=raw_choice, probabilities=probs
                            )
                        )
                    )
                ),
                labels=labels,
            )
            ref = note["doc" + slot]
            if ref.isdecimal():
                ref = "S" + ref
                if ref not in probs:
                    raise ValueError("Unknown reference")
            if r["choice"] != decoded:
                raise ValueError("Inconsistent choice")
            row = dict(
                word=r["word"], slot=slot, reference=ref, choice=decoded, candidates=len(probs) - 2
            )
            items.append(row)
            rows.append(row)
        a, b = items
        if a["candidates"] != b["candidates"]:
            raise ValueError("Candidate mismatch")
        pairs.append(
            dict(
                word=note["word"],
                reference=pair(a["reference"], b["reference"]),
                predicted=pair(a["choice"], b["choice"]),
                exact_both=int(all(i["choice"] == i["reference"] for i in items)),
            )
        )
    report = dict(
        total=metrics(rows),
        first_candidate_exact=sum(r["reference"] == "S1" for r in rows),
        by_reference={},
        pair_matrix={},
        exact_both=sum(r["exact_both"] for r in pairs),
        by_candidates={
            k: metrics([r for r in rows if (r["candidates"] == 1) == (k == "single")])
            for k in ("single", "multiple")
        },
    )
    for k in sorted({r["reference"] for r in rows if not r["reference"].startswith("S")}):
        report["by_reference"][k] = metrics([r for r in rows if r["reference"] == k])
    for k in ("same", "different", "one", "none"):
        report["pair_matrix"][k] = Counter(r["predicted"] for r in pairs if r["reference"] == k)
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "results"
        stage.mkdir()
        for filename, data in [("contexts.csv", rows), ("pairs.csv", pairs)]:
            write(stage / filename, data)
        (stage / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    (project if len(sys.argv) == 4 else compare)(*map(Path, sys.argv[1:]))
