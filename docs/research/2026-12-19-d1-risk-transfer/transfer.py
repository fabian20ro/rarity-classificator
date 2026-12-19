"""Frozen source-model ranking rules evaluated on archived D1 choices."""

from decimal import Decimal
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.d1_publication import _rename_exclusive

HERE = Path(__file__).resolve().parent
DOC = HERE.parent
inventory = runpy.run_path(str(DOC / "2026-12-19-independent-contexts/inventory.py"))
risk = runpy.run_path(str(DOC / "2026-12-19-nemotron-risk/risk.py"))
read, write = risk["read"], risk["write"]
RAW = ("winner", "unclear", "none", "sum", "fixed", "trained")
METHODS = RAW + tuple("pct_" + m for m in RAW)


def training(tmp):
    risk["replay"](tmp)
    groups = {"single": [], "multiple": []}
    for r in read(tmp / "votes.csv"):
        groups[r["group"]].append(
            dict(error=int(r["error"]), **{m: Decimal(r[m]) for m in RAW[:-1]})
        )
    return {g: (rows, risk["fit"](rows)) for g, rows in groups.items()}


def scores(p, choice, group, train, selected):
    result = dict(winner=1 - p[choice], unclear=p["unclear"], none=p["none_supported"])
    result["sum"] = result["unclear"] + result["none"]
    result["fixed"] = result["unclear" if group == "single" else "none"]
    result["trained"] = result[selected]
    for m in RAW:
        key = selected if m == "trained" else m
        result["pct_" + m] = risk["percentile"](train, key, result[m])
    return result


def budget(rows, method, k):
    ordered = risk["rank"](rows, method)
    cut = ordered[k - 1][method]
    higher = [r for r in rows if r[method] > cut]
    tied = [r for r in rows if r[method] == cut]
    left = k - len(higher)
    errors = sum(r["error"] for r in tied)
    certain = sum(r["error"] for r in higher)
    top = ordered[:k]
    found = sum(r["error"] for r in top)
    return dict(
        method=method,
        budget=k,
        found=found,
        supported=k - found,
        tie=int(len(tied) > left),
        minimum=certain + max(0, left - (len(tied) - errors)),
        maximum=certain + min(left, errors),
        strong=sum(r["winner"] <= Decimal(".10") for r in top),
        forms=len({r["word"] for r in top}),
        documents=len({r["doc_group"] for r in top}),
    )


def replay(out):
    with TemporaryDirectory(dir=out.parent) as tmp:
        tmp = Path(tmp)
        train = training(tmp / "train")
        inventory["replay"](tmp / "inventory")
        targets = {
            r["context_id"]: r
            for r in read(tmp / "inventory/inventory.csv")
            if r["status"] == "proxy"
        }
        predictions = inventory["checked"](
            DOC / "2026-11-09-d1-occurrence-sense/predictions.csv",
            "f3f7049fcf99505f3703c3b6f7191b0debb6a7abc8eba778105f110ba7ac327c",
        )
        rows = []
        for d in predictions:
            cid = d["context_id"]
            if cid not in targets:
                continue
            r = targets[cid]
            if (r["word"], r["candidates"], "complete") != (
                d["word"],
                d["candidate_count"],
                d["status"],
            ):
                raise ValueError("Incompatible occurrence")
            group = "single" if r["candidates"] == "1" else "multiple"
            choice = d["choice"]
            accept = choice.startswith("S")
            extra = (
                scores(
                    json.loads(d["probabilities_json"], parse_float=Decimal),
                    choice,
                    group,
                    *train[group],
                )
                if accept
                else dict.fromkeys(METHODS, "")
            )
            rows.append(
                dict(
                    word=r["word"],
                    slot=cid,
                    doc_group=r["doc_group"],
                    shared_host=r["shared_host"],
                    group=group,
                    choice=choice,
                    decision=r["decision"],
                    accepted=int(accept),
                    error=int(accept and r["decision"] == "rejected"),
                    **extra,
                )
            )
        if len(rows) != 156 or {r["slot"] for r in rows} != targets.keys():
            raise ValueError("Incomplete or duplicate D1 responses")
        summary = []
        results = []
        for name, data in [
            ("all", rows),
            ("new_host", [r for r in rows if r["shared_host"] == "0"]),
        ]:
            if len(data) != (156 if name == "all" else 120):
                raise ValueError("Unexpected cohort size")
            accepted = [r for r in data if r["accepted"]]
            for group in ("all", "single", "multiple"):
                subset = [r for r in data if group == "all" or r["group"] == group]
                votes = [r for r in subset if r["accepted"]]
                strong = [r for r in votes if r["winner"] <= Decimal(".10")]
                summary.append(
                    dict(
                        sample=name,
                        group=group,
                        n=len(subset),
                        accepted=len(votes),
                        errors=sum(r["error"] for r in votes),
                        strong=len(strong),
                        strong_errors=sum(r["error"] for r in strong),
                        missed=sum(
                            not r["accepted"] and r["decision"] == "eligible" for r in subset
                        ),
                    )
                )
            for m in METHODS:
                for k in (5, 10, 15):
                    results.append(dict(sample=name, **budget(accepted, m, k)))
        stage = tmp / "results"
        stage.mkdir()
        for filename, items in [("contexts", rows), ("coverage", summary), ("budgets", results)]:
            write(stage / (filename + ".csv"), items)
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
