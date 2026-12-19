"""Grouped out-of-fold ranking on frozen Choice predictions."""

from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.d1_publication import _rename_exclusive

HERE = Path(__file__).resolve().parent
pilot = runpy.run_path(str(HERE.parent / "2026-12-18-nemotron-sense-100/compare.py"))
read, write = pilot["read"], pilot["write"]
METHODS = ("winner", "unclear", "none", "sum", "fixed", "oof")


def fit(train):
    # Both signals share the same AUC denominator. Ties count half.
    def wins(key):
        return sum(
            (a[key] > b[key]) - (a[key] < b[key])
            for a in train
            if a["error"]
            for b in train
            if not b["error"]
        )

    return "none" if wins("none") > wins("unclear") else "unclear"


def percentile(train, key, value):
    if not train:
        raise ValueError("Empty percentile reference group")
    return Fraction(sum(2 * (r[key] < value) + (r[key] == value) for r in train), 2 * len(train))


def crossfit(rows, *, percentiles=False):
    fits = []
    for fold in range(5):
        for group in ("single", "multiple"):
            train = [r for r in rows if r["fold"] != fold and r["group"] == group]
            selected = fit(train)
            fits.append(
                dict(
                    fold=fold,
                    group=group,
                    train=len(train),
                    errors=sum(r["error"] for r in train),
                    selected=selected,
                )
            )
            for r in rows:
                if r["fold"] == fold and r["group"] == group:
                    r["oof"] = r[selected]
                    if percentiles:
                        for method in METHODS:
                            key = selected if method == "oof" else method
                            r["pct_" + method] = percentile(train, key, r[key])
    return fits


def rank(rows, method):
    return sorted(rows, key=lambda r: (-r[method], r["word"], r.get("slot", "")))


def evaluate(rows, pairs, methods=METHODS):
    results = []
    for method in methods:
        ordered = rank(rows, method)
        for k in (5, 10, 15):
            review = ordered[:k]
            flagged = {r["word"] for r in review}
            found = sum(r["error"] for r in review)
            item = dict(method=method, budget=k, found=found, supported=k - found)
            for name, group in pairs.items():
                affected = [r for r in group if r["word"] in flagged]
                item[name + "_false"] = sum(r["error"] for r in affected)
                item[name + "_correct"] = len(affected) - item[name + "_false"]
            results.append(item)
    direct = []
    for name, group in pairs.items():
        for method in methods:
            top = rank(group, method)[:3]
            found = sum(r["error"] for r in top)
            direct.append(
                dict(
                    group=name,
                    method=method,
                    found=found,
                    correct=len(top) - found,
                    words="|".join(r["word"] for r in top),
                )
            )
    return results, direct


def score(rows, pairs, *, percentiles):
    fits = crossfit(rows, percentiles=percentiles)
    methods = METHODS
    if percentiles:
        methods += tuple("pct_" + m for m in METHODS)
    shared = []
    for pair in pairs:
        if pair["predicted"] == "same":
            members = [r for r in rows if r["word"] == pair["word"]]
            shared.append(
                dict(
                    word=pair["word"],
                    error=int(pair["reference"] != "same"),
                    **{m: max(r[m] for r in members) for m in methods},
                )
            )
    strong = [r for r in shared if r["winner"] <= Decimal(".10")]
    return fits, dict(shared=shared, strong=strong), methods


def replay(out, *, percentiles=False):
    with TemporaryDirectory(dir=out.parent) as tmp:
        source = Path(tmp) / "predictions.csv"
        source.write_bytes((pilot["HERE"] / "predictions.csv").read_bytes())
        verified = Path(tmp) / "verified"
        pilot["compare"](source, verified)
        probs = {
            (r["word"], r["slot"]): json.loads(r["probabilities"], parse_float=Decimal)
            for r in read(source)
        }
        pairs = read(verified / "pairs.csv")
        words = sorted((r["word"] for r in pairs), key=lambda w: sha256(w.encode()).digest())
        folds = {w: i % 5 for i, w in enumerate(words)}
        rows = []
        for r in read(verified / "contexts.csv"):
            if not r["choice"].startswith("S"):
                continue
            word, slot = r["word"], r["slot"]
            p = probs[word, slot]
            single = r["candidates"] == "1"
            none, unclear = p["none_supported"], p["unclear"]
            rows.append(
                dict(
                    word=word,
                    slot=slot,
                    fold=folds[word],
                    group="single" if single else "multiple",
                    error=int(not r["reference"].startswith("S")),
                    winner=1 - p[r["choice"]],
                    unclear=unclear,
                    none=none,
                    sum=none + unclear,
                    fixed=unclear if single else none,
                )
            )
        fits, groups, methods = score(rows, pairs, percentiles=percentiles)
        results, direct = evaluate(rows, groups, methods)
        stage = Path(tmp) / "results"
        stage.mkdir()
        for name, data in [
            ("votes", rows),
            ("fits", fits),
            ("budgets", results),
            ("pairs", direct),
        ]:
            write(stage / (name + ".csv"), data)
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
