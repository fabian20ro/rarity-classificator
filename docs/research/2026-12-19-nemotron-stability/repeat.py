"""Measure partition and tie sensitivity on the frozen #131 pilot."""

from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.d1_publication import _rename_exclusive

HERE = Path(__file__).resolve().parent
risk = runpy.run_path(str(HERE.parent / "2026-12-19-nemotron-risk/risk.py"))
read, write = risk["read"], risk["write"]


def partition(words, seed):
    ordered = sorted(words, key=lambda w: sha256(f"{seed}:{w}".encode()).digest())
    return {word: i % 5 for i, word in enumerate(ordered)}


def boundary(ordered, key, k):
    cut = ordered[k - 1][key]
    tied = [r["error"] for r in ordered if r[key] == cut]
    split = ordered[k][key] == cut
    return split, split and len(set(tied)) > 1


def replay(out):
    with TemporaryDirectory(dir=out.parent) as tmp:
        base = Path(tmp) / "baseline"
        risk["replay"](base, percentiles=True)
        for name in ("votes", "fits", "budgets", "pairs"):
            expected = HERE.parent / "2026-12-19-nemotron-percentiles/results" / (name + ".csv")
            if expected.read_bytes() != (base / expected.name).read_bytes():
                raise ValueError("Changed #131 baseline")
        verified = Path(tmp) / "verified"
        pilot = risk["pilot"]
        pilot["compare"](pilot["HERE"] / "predictions.csv", verified)
        pairs = read(verified / "pairs.csv")
        words = [p["word"] for p in pairs]
        original = []
        for r in read(base / "votes.csv"):
            original.append(
                dict(
                    word=r["word"],
                    slot=r["slot"],
                    group=r["group"],
                    error=int(r["error"]),
                    **{m: Decimal(r[m]) for m in risk["METHODS"] if m != "oof"},
                )
            )
        stats = defaultdict(list)
        runs = []
        partitions = set()
        for seed in range(1, 101):
            folds = partition(words, seed)
            partitions.add(
                frozenset(frozenset(w for w in words if folds[w] == i) for i in range(5))
            )
            rows = [dict(r, fold=folds[r["word"]]) for r in original]
            fits, groups, methods = risk["score"](rows, pairs, percentiles=True)
            selected = Counter(f["group"] for f in fits if f["selected"] == "unclear")
            run = dict(
                seed=seed, single_unclear=selected["single"], multiple_unclear=selected["multiple"]
            )
            for name, data in dict(votes=rows, **groups).items():
                budgets = (5, 10, 15) if name == "votes" else (3,)
                control = risk["rank"](data, "unclear")
                for method in methods:
                    ordered = risk["rank"](data, method)
                    for k in budgets:
                        found = sum(r["error"] for r in ordered[:k])
                        delta = found - sum(r["error"] for r in control[:k])
                        split, changes = boundary(ordered, method, k)
                        flagged = {r["word"] for r in ordered[:k]}
                        gated = [r["error"] for r in groups["strong"] if r["word"] in flagged]
                        stats[name, k, method].append(
                            (found, delta, split, changes, 1 in gated, 0 in gated)
                        )
                        if method in ("oof", "pct_oof", "pct_fixed", "unclear"):
                            run[f"{name}_{k}_{method}"] = found
            runs.append(run)
        if len(partitions) != 100:
            raise ValueError("Repeated split")
        summary = []
        for (name, k, method), values in stats.items():
            found, delta, split, changes, false_hits, correct_hits = zip(*values)
            summary.append(
                dict(
                    population=name,
                    budget=k,
                    method=method,
                    mean=f"{sum(found) / len(found):.2f}",
                    minimum=min(found),
                    maximum=max(found),
                    wins=sum(d > 0 for d in delta),
                    draws=delta.count(0),
                    losses=sum(d < 0 for d in delta),
                    ties=sum(split),
                    sensitive=sum(changes),
                    runs_flagging_gated_false=sum(false_hits) if name == "votes" else "",
                    runs_flagging_gated_correct=sum(correct_hits) if name == "votes" else "",
                )
            )
        stage = Path(tmp) / "results"
        stage.mkdir()
        write(stage / "summary.csv", summary)
        write(stage / "runs.csv", runs)
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
