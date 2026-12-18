"""Verify private requests and serial execution, then export label-free probabilities."""

import csv
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
exp = runpy.run_path(str(HERE.parent / "2026-12-18-nemotron-diacritics/experiment.py"))


def project(work, output=None):
    rows = []
    times = []
    with (work / "paired/pairs.csv").open() as stream:
        pairs = list(csv.DictReader(stream))
    if len(pairs) != 14 or {p.stem for p in (work / "records").glob("*.json")} != {
        r["word_id"] for r in pairs
    }:
        raise ValueError("Incomplete records")
    for pair in pairs:
        filename = pair["word_id"] + ".json"
        d = json.loads((work / "records" / filename).read_text())
        old = json.loads((work.parent / "nemotron-2026-12-18/records" / filename).read_text())
        q = exp["variant"](d["request"], "original")
        a = d["response"]["answers"]["ro_score"]
        p = a["probabilities"]
        if (
            exp["digest"](q) != pair["enriched"]
            or q["state"]["word"] != pair["word"]
            or d["response"]["model"] != q["model"]
            or a["type"] != "score"
            or a["legend"] != dict(zip("01234", q["questions"]["ro_score"]["criteria"]))
            or set(p) != set("01234")
            or not all(0 <= v <= 1 for v in p.values())
            or abs(sum(p.values()) - 1) > 1e-6
        ):
            raise ValueError("Invalid response or request")
        senses = q["state"]["evidence"]["senses"]
        if len(senses) != int(pair["senses"]) or not senses:
            raise ValueError("Missing evidence")
        senses.clear()
        if q != old["request"] or exp["digest"](q) != pair["control"]:
            raise ValueError("Unexpected prompt difference")
        times.append((d["start"], d["end"]))
        rows.append(
            dict(
                word_id=pair["word_id"],
                word=pair["word"],
                missing_pos=pair["missing_pos"],
                senses=pair["senses"],
                tokens=d["response"]["usage"]["input_tokens"],
                control=pair["control"],
                enriched=pair["enriched"],
                **{f"p_L{i + 1}": p[str(i)] for i in range(5)},
            )
        )
    times.sort()
    if any(a >= b for a, b in times) or any(t[1] > u[0] for t, u in zip(times, times[1:])):
        raise ValueError("Invalid timing")
    with (output or HERE / "probabilities.csv").open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    project(Path(sys.argv[1]))
