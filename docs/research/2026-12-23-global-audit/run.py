"""Global post-apply snapshot, protected controls and paired source comparisons."""

import csv
import hashlib
import json
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

if not __debug__:
    raise RuntimeError("Assertions required")
root, out = map(Path, sys.argv[1:3])
here = Path(__file__).resolve().parent


def load(name):
    return json.loads((here.parent / name / "results/inputs.json").read_text())


pins = {
    **load("2026-12-22-final-audit"),
    **load("2026-12-22-spelling-fallback"),
    "nemotron-export255-2026-12-22/results/inventory.csv": "4e3f98612104a5da564f1e84d815324ea35f0648e399591d0dafbdca3aa13fd6",
}


def read(name):
    p = (here.parent if name.startswith("2026-") else root) / name
    assert hashlib.sha256(p.read_bytes()).hexdigest() == pins[name], name
    with p.open(newline="") as f:
        yield from csv.DictReader(f)


def index(name, key="word"):
    data = {}
    for r in read(name):
        assert r[key] not in data
        data[r[key]] = r
    return data


def write(name, rows):
    with (out / (name + ".csv")).open("x", newline="") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


controls = index("2026-12-22-final-audit/results/predictions.csv")
snap = index(
    "nemotron-batch-2026-12-22/production-2026-12-22/post-0vepmy9j/snapshot.csv",
    "word_id",
)
held = index("nemotron-batch-2026-12-22/package/held.csv", "word_id")
fw = index("fineweb-2026-10-26/source/frequencies.csv", "word_id")
co = index("corola-2026-10-28/source/frequencies.csv", "word_id")
wf = index("offline-wordfreq-2026-10-24/export/scores.csv", "word_id")
assert fw.keys() == co.keys() == wf.keys()
data = {}
seen = set()
base_ids = set()
for r in read("nemotron-export255-2026-12-22/results/inventory.csv"):
    i, w, k = r["word_id"], r["word"], r["research_id"]
    assert i not in seen and k not in base_ids
    seen.add(i)
    base_ids.add(k)
    for x in (snap[i], wf[k], fw[k], co[k]):
        assert (x["word"], x["type"]) == (w, r["type"])
    current = int(snap[i]["rarity_level"])
    assert current == int(r["previous_level" if i in held else "final_level"])
    assert (w in controls) == (r["protected"] == "1")
    assert wf[k]["rarity_level"] == r["baseline_level"]
    f, c = fw[k], co[k]
    hz = int(f["host_count"])
    rate = float(wf[k]["frequency"] or 0)
    row = dict(
        word=w,
        current=current,
        baseline=int(r["baseline_level"]),
        route="held" if i in held else r["reason"],
        minimal=int(r["minimal"] or 0),
        dictionary=int(r["dictionary"] or 0),
        wordfreq=rate,
        fineweb=int(f["count"]) / int(f["token_total"]),
        corola=int(c["count"]) / int(c["token_total"]),
        hosts=hz,
        fw_ok=int(f["count"]) >= 5 and int(f["document_count"]) >= 3 and hz >= 2,
        co_ok=int(c["count"]) >= 5,
    )
    assert data.setdefault(w, row) == row, w
assert (
    seen == snap.keys()
    and base_ids == wf.keys()
    and len(data) == 75147
    and len(snap) == 77698
)
assert len(controls) == 200 and all(
    data[w]["current"] == int(r["truth"]) for w, r in controls.items()
)
auto = [r for w, r in data.items() if w not in controls]
assert sum(r["current"] != r["baseline"] for r in auto) == 3720
out.mkdir(exist_ok=True)
dist = []
for label, values in [
    ("IDs", [int(r["rarity_level"]) for r in snap.values()]),
    ("forms", [r["current"] for r in data.values()]),
    ("protected", [data[w]["current"] for w in controls]),
    ("automatic", [r["current"] for r in auto]),
    ("baseline_auto", [r["baseline"] for r in auto]),
    ("wordfreq", [r["current"] for r in auto if r["wordfreq"]]),
    ("fallback", [r["current"] for r in auto if not r["wordfreq"]]),
]:
    assert set(values) <= set(range(1, 6))
    dist.append(
        dict(
            group=label,
            n=len(values),
            **{f"L{k}": values.count(k) for k in range(1, 6)},
        )
    )
write("distribution", dist)

metrics = []
pairs = []


def compare(group, rs, methods):
    for a, b in combinations(methods, 2):
        vs = [(int(r[a]), int(r[b])) for r in rs if r[a] and r[b]]
        pairs.append(
            dict(
                group=group,
                a=a,
                b=b,
                n=len(vs),
                gap2=sum(abs(x - y) >= 2 for x, y in vs),
                gap3=sum(abs(x - y) >= 3 for x, y in vs),
                a_lower2=sum(y - x >= 2 for x, y in vs),
                a_higher2=sum(x - y >= 2 for x, y in vs),
                swap45=sum({x, y} == {4, 5} for x, y in vs),
            )
        )


for group in ("150", "50"):
    rows = [r for r in controls.values() if r["cohort"] == group]
    assert len(rows) == int(group)
    compare(group, rows, ["final_oof", "oof", "minimal", "gpt", "d1", "qwen"])
    for method in (
        "oof",
        "final_oof",
        "frozen",
        "final_frozen",
        "minimal",
        "gpt",
        "d1",
        "qwen",
    ):
        for level in range(6):
            vs = [
                (int(r["truth"]), int(r[method]), int(r["final_oof"]))
                for r in rows
                if r[method] and (not level or int(r["truth"]) == level)
            ]
            metrics.append(
                dict(
                    group=group,
                    method=method,
                    truth=level or "all",
                    n=len(vs),
                    exact=sum(y == p for y, p, _ in vs),
                    under2=sum(y - p >= 2 for y, p, _ in vs),
                    over2=sum(p - y >= 2 for y, p, _ in vs),
                    severe=sum(abs(y - p) >= 2 for y, p, _ in vs),
                    fixed_vs_final=sum(abs(y - p) < 2 <= abs(y - b) for y, p, b in vs),
                    added_vs_final=sum(abs(y - b) < 2 <= abs(y - p) for y, p, b in vs),
                    to4=sum(p == 4 for _, p, _ in vs),
                    to5=sum(p == 5 for _, p, _ in vs),
                )
            )
write("errors", metrics)
compare("auto", auto, ["baseline", "current", "minimal", "dictionary"])
judges = index("omni-1000-2026-11-07/comparison/comparison.csv")
other = [
    dict(r, current=data[w]["current"], baseline=data[w]["baseline"])
    for w, r in judges.items()
    if w not in controls
]
assert len(other) == 950
compare("950", other, ["current", "baseline", "gpt", "score", "qwen"])
write("disagreements", pairs)


def ratios(rows):
    for a, b in combinations(["wordfreq", "fineweb", "corola"], 2):
        vs = [
            r[a] / r[b]
            for r in rows
            if r[a]
            and r[b]
            and ("fineweb" not in (a, b) or r["fw_ok"])
            and ("corola" not in (a, b) or r["co_ok"])
        ]
        yield dict(
            a=a,
            b=b,
            n=len(vs),
            over10=sum(v >= 10 for v in vs),
            under10=sum(v <= 0.1 for v in vs),
            gap100=sum(v >= 100 or v <= 0.01 for v in vs),
        )


write("ratios", list(ratios(auto)))
groups = []
for name, rs in [
    ("auto", auto),
    ("fallback4", [r for r in auto if not r["wordfreq"] and r["current"] == 4]),
    ("fallback5", [r for r in auto if not r["wordfreq"] and r["current"] == 5]),
    (
        "minimal_lower2",
        [r for r in auto if r["minimal"] and r["current"] - r["minimal"] >= 2],
    ),
    ("baseline_gap2", [r for r in auto if abs(r["current"] - r["baseline"]) >= 2]),
]:
    groups.append(
        dict(
            group=name,
            n=len(rs),
            both=sum(r["fw_ok"] and r["co_ok"] for r in rs),
            fw_only=sum(r["fw_ok"] and not r["co_ok"] for r in rs),
            co_only=sum(r["co_ok"] and not r["fw_ok"] for r in rs),
            neither=sum(not r["co_ok"] and not r["fw_ok"] for r in rs),
            both_1pm=sum(
                r["fw_ok"] and r["co_ok"] and min(r["fineweb"], r["corola"]) >= 1e-6
                for r in rs
            ),
            no_minimal=sum(not r["minimal"] for r in rs),
        )
    )
write("support", groups)
print(
    Counter(
        r["route"]
        for r in auto
        if r["minimal"] and abs(r["current"] - r["minimal"]) >= 2
    )
)


# Measure signal reach without changing scores. Keep private corpus evidence local.
def signals(r, score):
    both = r["fw_ok"] and r["co_ok"]
    return dict(
        level4_both=score == 4 and both,
        level4_both_1pm=score == 4 and both and min(r["fineweb"], r["corola"]) >= 1e-6,
        level4_co_only=score == 4 and r["co_ok"] and not r["fw_ok"],
        wordfreq_alt=bool(r["wordfreq"]) and r["alt"],
        wordfreq_10x=bool(r["wordfreq"])
        and r["co_ok"]
        and r["wordfreq"] >= 10 * r["corola"],
        wordfreq_alt10=bool(r["wordfreq"])
        and r["alt"]
        and r["co_ok"]
        and r["wordfreq"] >= 10 * r["corola"],
        fw_co10=both
        and max(r["fineweb"], r["corola"]) >= 10 * min(r["fineweb"], r["corola"]),
    )


inventory = index("nemotron-coverage-2026-12-18/results/inventory.csv")
for w, r in data.items():
    i = inventory[w]
    r["alt"] = int(i["inventory_alt"]) > 0 or int(i["wordfreq_alt"]) > 0
    assert float(i["exact_frequency"] or 0) == r["wordfreq"]
totals = []
for name in signals(auto[0], 4):
    row = dict(signal=name, exposed=sum(signals(r, r["current"])[name] for r in auto))
    for group in ("150", "50"):
        hits = [
            r
            for w, r in controls.items()
            if r["cohort"] == group and signals(data[w], int(r["final_oof"]))[name]
        ]
        row["n" + group] = len(hits)
        row["severe" + group] = sum(
            abs(int(r["truth"]) - int(r["final_oof"])) >= 2 for r in hits
        )
        row["exact" + group] = sum(r["truth"] == r["final_oof"] for r in hits)
        if name.startswith(("level4", "wordfreq")):
            delta = -1 if name.startswith("level4") else 1
            cases = [(int(r["truth"]), int(r["final_oof"])) for r in hits]
            row["fixed" + group] = sum(
                abs(y - p) >= 2 > abs(y - p - delta) for y, p in cases
            )
            row["added" + group] = sum(
                abs(y - p) < 2 <= abs(y - p - delta) for y, p in cases
            )
            row["exact_after" + group] = sum(y == p + delta for y, p in cases)
            print(
                name,
                group,
                [
                    (r["word"], r["truth"], r["final_oof"])
                    for r in hits
                    if name == "level4_both_1pm"
                    or abs(int(r["truth"]) - int(r["final_oof"]) - delta) >= 2
                ],
            )
    totals.append(row)
write("signals", [{k: r.get(k, "") for k in totals[0]} for r in totals])
write(
    "model_gaps",
    [
        dict(
            word=r["word"],
            current=r["current"],
            baseline=r["baseline"],
            minimal=r["minimal"],
            route=r["route"],
        )
        for r in auto
        if r["minimal"] and abs(r["current"] - r["minimal"]) >= 2
    ],
)
write(
    "shared950",
    [
        dict(word=r["word"], current=r["current"], gpt=r["gpt"], d1=r["score"])
        for r in other
        if min(abs(r["current"] - int(r[k])) for k in ("gpt", "score")) >= 2
    ],
)
print(
    "950 shared",
    Counter(
        (r["current"], r["gpt"], r["score"])
        for r in other
        if min(abs(r["current"] - int(r[k])) for k in ("gpt", "score")) >= 2
    ),
)
assert all(
    (r["spelling"] == "alt") == data[w]["alt"]
    for w, r in controls.items()
    if data[w]["wordfreq"]
)
assert len(held) == 58 and len({r["word"] for r in held.values()}) == 55
assert sum(r["minimal"] != 0 for r in auto) == 9546
assert (
    sum(
        r["severe"]
        for r in metrics
        if r["method"] == "final_oof" and r["truth"] == "all"
    )
    == 16
)

# CoRoLa-derived subsets stay in the local research archive.
if len(sys.argv) == 4:
    private = Path(sys.argv[3])
    private.mkdir(exist_ok=False)
    for name in ("level4_both_1pm", "wordfreq_alt10"):
        selected = [r for r in auto if signals(r, r["current"])[name]]
        with (private / (name + ".csv")).open("x", newline="") as f:
            writer = csv.DictWriter(f, selected[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(selected)
