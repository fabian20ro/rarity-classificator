"""Replay the strong Nemotron votes against frozen occurrence evidence."""

from collections import defaultdict
from decimal import Decimal
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.occurrence_evidence import _digest

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "2026-12-19-nemotron-transfer-156"
EVIDENCE = HERE.parent / "2026-11-09-occurrence-evidence"
source = runpy.run_path(str(BASE / "compare.py"))
read, write = source["read"], source["write"]
checked = source["study"]["inventory"]["checked"]


def verify_archive(root, rows, links):
    runner = runpy.run_path(str(BASE / "run.py"))
    grid = runner["grid"](root / "occurrence-sense-2026-11-09")
    reviews = {
        r["context_id"]: r
        for r in checked(
            root / "usage-evidence-2026-11-08/package/contexts.csv",
            "d56ea71ab8b125f879e9e4341c8146c12eca43acec09ffd16dd7f21882d4d72f",
        )
    }
    requests = {r["context_id"]: r["request"] for r in read(BASE / "predictions.csv")}
    hosts = defaultdict(list)
    for row in rows:
        cid = row["slot"]
        q = grid[row["word"], cid]
        state = q["state"]
        review = reviews[cid]
        text = review["context"]
        if (
            runner["digest"](q) != requests[cid]
            or text != state["context"]
            or review["decision"] != row["decision"]
            or _digest(text) != row["context_sha256"]
            or text[int(row["start"]) : int(row["end"])] != row["token"]
            or state["candidates"]
            != [
                dict(id=f"S{i + 1}", **json.loads(link["sense_json"]))
                for i, link in enumerate(links[cid])
            ]
        ):
            raise ValueError(f"Archive differs for {cid}")
        hosts[urlsplit(review["url"]).hostname].append(row)
    print(
        "Host counts (rejected, eligible)",
        sorted(
            (sum(r["error"] == "1" for r in group), sum(r["error"] == "0" for r in group))
            for group in hosts.values()
            if any(r["error"] == "1" for r in group)
        ),
    )


def bind(row, occ, links, prediction):
    token = json.loads(occ["token_json"])
    probs = json.loads(prediction["probabilities"], parse_float=Decimal)
    if (
        row["word"] != occ["word"]
        or token["text"] != row["word"]
        or [token[k] for k in ("start", "end")] != [int(occ[k]) for k in ("start", "end")]
        or len(links) != len(probs) - 2
        or any(
            link["occurrence_id"] != occ["occurrence_id"]
            or int(link["sense_index"]) != i
            or _digest(json.loads(link["sense_json"])) != link["sense_sha256"]
            for i, link in enumerate(links)
        )
    ):
        raise ValueError(f"Occurrence or candidates differ for {row['slot']}")
    chosen = links[int(row["choice"][1:]) - 1]
    sense = json.loads(chosen["sense_json"])
    return dict(
        **{
            k: row[k]
            for k in ("word", "slot", "shared_host", "choice", "d1_choice", "decision", "error")
        },
        probability=probs[row["choice"]],
        token=token["text"],
        pos=token["pos"],
        lemma=token["lemma"],
        morph=json.dumps(token["morph"], sort_keys=True),
        candidates=len(links),
        compatible=sum(link["status"] == "candidate" for link in links),
        **{
            k: occ[k]
            for k in ("start", "end", "context_sha256", "language_status", "quality_status")
        },
        **{k: chosen[k] for k in ("pos_status", "number_status", "status", "sense_sha256")},
        lexical_pos=sense["pos"],
        grammar=json.dumps(sense["grammar"]),
        usage=json.dumps(sense["usage_labels"]),
    )


def replay(out, archive=None):
    occurrences = checked(
        EVIDENCE / "occurrences.csv",
        "cc73c751c09dc06ee3d828a171112c1f125d7dfba083fdc8fb24bd59f87d3f47",
    )
    links = defaultdict(list)
    for link in checked(
        EVIDENCE / "links.csv", "40874dde296994ca64a2fe3b90af3394c282e35ad23b31f5d717209c408054d6"
    ):
        links[link["context_id"]].append(link)
    predictions = {r["context_id"]: r for r in read(BASE / "predictions.csv")}
    with TemporaryDirectory(dir=out.parent) as tmp:
        tmp = Path(tmp)
        source["replay"](tmp / "paired")
        rows = []
        for r in read(tmp / "paired/contexts.csv"):
            if r["accepted"] != "1" or Decimal(r["winner"]) > Decimal("0.10"):
                continue
            cid = r["slot"]
            (occ,) = [o for o in occurrences if o["context_id"] == cid]
            links[cid].sort(key=lambda link: int(link["sense_index"]))
            rows.append(bind(r, occ, links[cid], predictions[cid]))
        if archive:
            verify_archive(archive, rows, links)
        stage = tmp / "audit"
        stage.mkdir()
        write(stage / "votes.csv", rows)
        write(stage / "errors.csv", [r for r in rows if r["error"] == "1"])
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    replay(*map(Path, sys.argv[1:]))
