"""Private text projection and public offline replay."""

from decimal import Decimal
from pathlib import Path
import re
import runpy
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit


HERE = Path(__file__).resolve().parent
audit = runpy.run_path(str(HERE.parent / "2026-12-19-nemotron-strong-errors/audit.py"))
checked, write, read = audit["checked"], audit["write"], audit["read"]
FLAGS = ("repeat", "disconnect", "fragment")


def signals(text):
    parts = [
        re.findall(r"[^\W\d_]+", s)
        for s in re.split(r"[.!?\n]+", text.casefold().replace("\\n", "\n"))
    ]
    parts = [p for p in parts if p]
    words = [w for p in parts for w in p]
    pairs = list(zip(words, words[1:]))
    roots = [[w[:4] for w in p if len(w) >= 4] for p in parts]
    return dict(
        repeat=int(len(set(pairs)) < len(pairs)),
        disconnect=int(
            any(min(len(a), len(b)) >= 3 and set(a).isdisjoint(b) for a, b in zip(roots, roots[1:]))
        ),
        fragment=int(sum(len(p) <= 3 for p in parts[1:-1]) >= 2),
    )


def project(root, out):
    old = checked(
        root / "usage-evidence-2026-11-08/package/contexts.csv",
        "d56ea71ab8b125f879e9e4341c8146c12eca43acec09ffd16dd7f21882d4d72f",
    )
    ids = set((audit["BASE"] / "ids.txt").read_text().splitlines())
    subset = {r["context_id"]: r for r in old if r["context_id"] in ids}
    dominant = urlsplit(
        next(r["url"] for cid, r in subset.items() if cid.startswith("630c1d"))
    ).hostname
    write(
        out,
        [
            dict(
                slot=cid,
                **signals(subset[cid]["context"]),
                dominant=int(urlsplit(subset[cid]["url"]).hostname == dominant),
            )
            for cid in sorted(ids)
        ],
    )


def compare(rows):
    results = []
    for sample, data in [
        ("all", rows),
        ("new_host", [r for r in rows if r["shared_host"] == "0"]),
        ("omit_dominant", [r for r in rows if r["dominant"] == "0"]),
    ]:
        for threshold in ("all", "90"):
            accepted = [
                r
                for r in data
                if r["accepted"] == "1"
                and (threshold == "all" or Decimal(r["winner"]) <= Decimal(".10"))
            ]
            for rule in ("none", *FLAGS, "any", "two"):

                def blocks(row):
                    hits = sum(int(row[k]) for k in FLAGS)
                    return {"none": False, "any": hits > 0, "two": hits >= 2}.get(
                        rule, row.get(rule) == "1"
                    )

                dropped = [r for r in accepted if blocks(r)]
                rejected = sum(r["decision"] == "rejected" for r in accepted)
                removed = sum(r["decision"] == "rejected" for r in dropped)
                results.append(
                    dict(
                        sample=sample,
                        n=len(data),
                        threshold=threshold,
                        rule=rule,
                        flagged=sum(map(blocks, data)),
                        false_removed=removed,
                        correct_lost=len(dropped) - removed,
                        false_left=rejected - removed,
                        correct_left=len(accepted) - rejected - len(dropped) + removed,
                    )
                )
    return results


def replay(out):
    features = checked(HERE / "signals.csv", (HERE / "signals.sha256").read_text().strip())
    index = {r["slot"]: r for r in features}
    with TemporaryDirectory(dir=out.parent) as tmp:
        base = Path(tmp) / "paired"
        audit["source"]["replay"](base)
        rows = read(base / "contexts.csv")
        if len(features) != len(rows) or set(index) != {r["slot"] for r in rows}:
            raise ValueError("Changed cohort")
        write(out, compare([r | index[r["slot"]] for r in rows]))


if __name__ == "__main__":
    if len(sys.argv) == 3:
        project(Path(sys.argv[1]), Path(sys.argv[2]))
    else:
        replay(Path(sys.argv[1]))
