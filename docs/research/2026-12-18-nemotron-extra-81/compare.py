"""Private projection and public comparison against the original relation only."""

from collections import Counter, defaultdict
from decimal import Decimal
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.dataset import _sha256
from classificator.evaluation.d1_publication import _rename_exclusive

HERE = Path(__file__).resolve().parent
PILOT = HERE.parent / "2026-12-18-nemotron-sense-100"
pilot = runpy.run_path(str(PILOT / "compare.py"))
read, write = pilot["read"], pilot["write"]


def project(source, out):
    rows = read(source)
    slots = Counter()
    for r in rows:
        r.pop("document")
        slots[r["word"]] += 1
        r["slot"] = slots[r["word"]] + 2
    write(out, rows)


def votes(rows):
    result = Counter()
    for r in rows:
        label = r["choice"]
        if label.startswith("S") and json.loads(r["probabilities"], parse_float=Decimal)[
            label
        ] >= Decimal(".90"):
            result[label] += 1
    return result


def decide(original, extra):
    old, new = votes(original), votes(extra)

    def quorum(counts):
        return {k for k, v in counts.items() if v >= 2}

    base = quorum(old)
    return dict(base=base, expanded=quorum(old + new), bridge=base | (old.keys() & new.keys()))


def compare(source, out):
    if _sha256(source) != (HERE / "predictions.sha256").read_text().strip():
        raise ValueError("Changed predictions")
    with TemporaryDirectory(dir=out.parent) as tmp:
        verified = Path(tmp) / "verified"
        pilot["compare"](PILOT / "predictions.csv", verified)
        old, new = defaultdict(list), defaultdict(list)
        for r in read(PILOT / "predictions.csv"):
            old[r["word"]].append(r)
        raw = read(source)
        if len(raw) != 81 or len({r["request"] for r in raw}) != 81:
            raise ValueError("Invalid response grid")
        for r in raw:
            w = r["word"]
            if (
                int(r["slot"]) != 3 + len(new[w])
                or json.loads(r["probabilities"]).keys()
                != json.loads(old[w][0]["probabilities"]).keys()
            ):
                raise ValueError("Inconsistent choices or slots")
            new[w].append(r)
        for form in read(HERE.parent / "2026-12-18-fineweb-50/results/forms.csv"):
            if len(new[form["word"]]) != int(form["capacity"]):
                raise ValueError("Wrong per-form count")
        refs = {r["word"]: r["reference"] for r in read(verified / "contexts.csv")}
        rows = []
        for pair in read(verified / "pairs.csv"):
            w = pair["word"]
            positive = pair["reference"] == "same"
            choices = decide(old[w], new[w])
            rows.append(
                dict(
                    word=w,
                    reference=pair["reference"],
                    representative=refs[w] if positive else "",
                    extra=len(new[w]),
                    **{k: "|".join(sorted(v)) for k, v in choices.items()},
                )
            )
        report = {}
        for policy in ("base", "expanded", "bridge"):
            kept = [r for r in rows if r[policy]]
            plus = [r for r in kept if r["reference"] == "same"]
            report[policy] = dict(
                confirmed=len(kept),
                correct=len(plus),
                false=len(kept) - len(plus),
                exact=sum(r["representative"] in r[policy].split("|") for r in plus),
                conflicts=sum("|" in r[policy] for r in kept),
                recovered=sorted(r["word"] for r in plus if not r["base"]),
                introduced=sorted(
                    r["word"] for r in kept if not r["base"] and r["reference"] != "same"
                ),
            )
        stage = Path(tmp) / "results"
        stage.mkdir()
        write(stage / "forms.csv", rows)
        (stage / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    (project if sys.argv[1] == "project" else compare)(*map(Path, sys.argv[2:]))
