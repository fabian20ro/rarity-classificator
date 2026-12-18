"""Select at most two new witnesses in sample order, without audit labels."""

from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path
import runpy
import sys
from urllib.parse import urlparse

from classificator.evaluation.dataset import _sha256, _write_csv

HERE = Path(__file__).resolve().parent
DOC = HERE.parent
pilot = runpy.run_path(str(DOC / "2026-12-18-nemotron-sense-100/run.py"))
screen = runpy.run_path(str(DOC / "2026-12-18-fineweb-50/audit.py"))
native = pilot["native"]
digest = pilot["digest"]


def select(items, pos):
    original = items[:2]
    hosts = {urlparse(c["url"]).hostname for c, _ in original}
    texts = {c["context"] for c, _ in original}
    candidates = [
        (c, o)
        for c, o in items[2:]
        if urlparse(c["url"]).hostname not in hosts
        and c["context"] not in texts
        and screen["classify"](c, o, pos) == "compatible"
    ]
    for a, b in combinations(candidates, 2):
        if (
            a[0]["context"] != b[0]["context"]
            and urlparse(a[0]["url"]).hostname != urlparse(b[0]["url"]).hostname
        ):
            return [a, b]
    return candidates[:1]


def grid(root):
    folder = root / "nemotron-strict-2026-12-18/final"
    inputs = {r["word"]: r for r in native["load_grid"](folder)}
    targets = screen["collector"]["targets"](root)
    work = root / "fineweb-50-2026-12-18"
    contexts = work / "source/concordances.csv"
    pos = work / "pos.csv"
    frozen = json.loads((DOC / "2026-12-18-fineweb-50/results/report.json").read_text())
    if _sha256(contexts) != frozen["concordances_sha256"] or _sha256(pos) != frozen["pos_sha256"]:
        raise ValueError("Changed witnesses")
    groups = defaultdict(list)
    for c, o in zip(pilot["read"](contexts), pilot["read"](pos), strict=True):
        if (c["word"], c["sha256"]) != (o["word"], o["document"]):
            raise ValueError("Changed document")
        groups[c["word"]].append((c, o))
    queries = {}
    for w, items in groups.items():
        source = native["request"](folder, inputs[w], "defined")
        senses = source["state"]["evidence"]["senses"]
        for c, o in select(items, targets[w]["pos"]):
            hit = min(json.loads(o["occurrences_json"]), key=lambda h: h["start"])
            queries[w, c["sha256"]] = pilot["payload"](w, c["context"], hit, senses)
    if (
        len(queries) != 81
        or len({w for w, _ in queries}) != 42
        or len({digest(q) for q in queries.values()}) != 81
    ):
        raise ValueError("Unexpected selection")
    return queries


if __name__ == "__main__":
    queries = grid(Path(sys.argv[1]))
    if len(sys.argv) == 2:
        print(digest(list(queries.values())))
    else:
        work = Path(sys.argv[2])
        rows = pilot["process_queries"](
            queries, work, HERE / "requests.sha256", sys.argv[3:] == ["collect"]
        )
        _write_csv(work / "predictions.csv", list(rows[0]), rows)
