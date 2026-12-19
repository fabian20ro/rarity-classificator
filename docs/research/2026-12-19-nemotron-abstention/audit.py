"""Offline diagnostic on the original audited occurrences only."""

from decimal import Decimal
import json
from pathlib import Path
import runpy
from statistics import median
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.d1_publication import _rename_exclusive

HERE = Path(__file__).resolve().parent
PILOT = HERE.parent / "2026-12-18-nemotron-sense-100"
pilot = runpy.run_path(str(PILOT / "compare.py"))
read, write = pilot["read"], pilot["write"]


def observe(row, probs):
    supported = row["reference"].startswith("S")
    accepts = row["choice"].startswith("S")
    mass = probs["none_supported"] + probs["unclear"]
    return dict(
        **row,
        kind="supported" if supported else row["reference"],
        supported=int(supported),
        accepts=int(accepts),
        p_none=probs["none_supported"],
        p_unclear=probs["unclear"],
        p_no_vote=mass,
        strong=int(accepts and probs[row["choice"]] >= Decimal(".90")),
        veto=int(accepts and mass >= Decimal(".50")),
    )


def auc(rows, key):
    # Higher scores should rank unsupported occurrences first.
    yes = [r[key] for r in rows if r["supported"]]
    no = [r[key] for r in rows if not r["supported"]]
    if not yes or not no:
        return ""
    return f"{sum((a > b) + 0.5 * (a == b) for a in no for b in yes) / (len(no) * len(yes)):.4f}"


def summarize(rows, group, kind):
    supported = [r for r in rows if r["supported"]]
    other = [r for r in rows if not r["supported"]]
    scores = ["p_none", "p_unclear", "p_no_vote"]
    return dict(
        group=group,
        kind=kind,
        n=len(rows),
        supported=len(supported),
        false_accept=sum(r["accepts"] for r in other),
        strong_false_accept=sum(r["strong"] for r in other),
        false_reject=sum(r["choice"] == "none_supported" for r in supported),
        missed_unclear=sum(r["choice"] == "unclear" for r in supported),
        rejected=sum(r["choice"] == "none_supported" for r in rows),
        unclear=sum(r["choice"] == "unclear" for r in rows),
        veto_saved=sum(r["veto"] for r in other),
        veto_lost=sum(r["veto"] for r in supported),
        **{"median_" + k: f"{median(r[k] for r in rows):.5f}" for k in scores},
        **{"auc_" + k: auc(rows, k) for k in scores},
    )


def replay(out):
    with TemporaryDirectory(dir=out.parent) as tmp:
        source = Path(tmp) / "predictions.csv"
        source.write_bytes((PILOT / "predictions.csv").read_bytes())
        verified = Path(tmp) / "verified"
        pilot["compare"](source, verified)
        probs = {
            (r["word"], r["slot"]): json.loads(r["probabilities"], parse_float=Decimal)
            for r in read(source)
        }
        rows = [observe(r, probs[r["word"], r["slot"]]) for r in read(verified / "contexts.csv")]
        groups = {"all": rows, "multiple": [r for r in rows if int(r["candidates"]) > 1]}
        for n in sorted({r["candidates"] for r in rows}, key=int):
            groups[n] = [r for r in rows if r["candidates"] == n]
        summary = []
        for group, items in groups.items():
            summary.append(summarize(items, group, "all"))
            accepted = [r for r in items if r["accepts"]]
            if accepted:
                summary.append(summarize(accepted, group, "accepted"))
            for k in ["unsupported", *sorted({r["kind"] for r in items})]:
                subset = [
                    r
                    for r in items
                    if (not r["supported"] if k == "unsupported" else r["kind"] == k)
                ]
                if subset:
                    summary.append(summarize(subset, group, k))
        stage = Path(tmp) / "results"
        stage.mkdir()
        write(stage / "contexts.csv", rows)
        write(stage / "groups.csv", summary)
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
