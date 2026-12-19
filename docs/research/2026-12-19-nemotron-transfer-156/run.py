"""Replay a frozen D1 request grid, replacing only the model identifier."""

import csv
import json
from pathlib import Path
import runpy
import sys

from classificator.evaluation.dataset import _sha256

HERE = Path(__file__).resolve().parent
DOC = HERE.parent
pilot = runpy.run_path(str(DOC / "2026-12-18-nemotron-sense-100/run.py"))
digest = pilot["digest"]


def grid(archive):
    frozen = archive / "frozen-requests.json"
    if _sha256(frozen) != "7cd2645be1e144ea8269020719af2768c81538f66c496ecf7847f52091434d5c":
        raise ValueError("Changed D1 requests")
    selected = set((HERE / "ids.txt").read_text().splitlines())
    queries = {}
    for row in json.loads(frozen.read_text()):
        cid = row["context_id"]
        if cid not in selected:
            continue
        state = row["state"]
        if set(state) != {
            "word",
            "context",
            "occurrence",
            "observed_analysis",
            "candidates",
        } or set(state["observed_analysis"]) != {"pos", "morph"}:
            raise ValueError("Unexpected prompt fields")
        path = archive / "campaigns/all/sense/records" / (row["record_id"] + ".json")
        q = dict(model="d1-omni-2b", state=state, questions=dict(compatibility=row["question"]))
        if json.loads(path.read_text())["request"] != q:
            raise ValueError("D1 request mismatch")
        queries[state["word"], cid] = dict(q, model=pilot["native"]["MODEL"])
    if (
        len(queries) != 156
        or {cid for _, cid in queries} != selected
        or len({digest(q) for q in queries.values()}) != 156
    ):
        raise ValueError("Invalid request grid")
    return queries


if __name__ == "__main__":
    queries = grid(Path(sys.argv[1]))
    if len(sys.argv) == 2:
        print(digest(list(queries.values())))
    else:
        work = Path(sys.argv[2])
        rows = pilot["process_queries"](
            queries, work, HERE / "requests.sha256", sys.argv[3:] == ["collect"], token_limit=8192
        )
        with (work / "predictions.csv").open("x", newline="") as stream:
            writer = csv.DictWriter(
                stream,
                fieldnames=["word", "context_id", "request", "choice", "probabilities"],
                lineterminator="\n",
            )
            writer.writeheader()
            for row in rows:
                row["context_id"] = row.pop("document")
                writer.writerow(row)
