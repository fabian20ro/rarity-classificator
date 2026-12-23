"""Offline comparison of archived automatic predictions, before human overrides."""

from collections import Counter, defaultdict
from pathlib import Path
import csv
import hashlib
import json
import sys

root, out = map(Path, sys.argv[1:])
inputs = {}
if not __debug__:
    raise RuntimeError("Enable validation")


def read(name):
    path = root / name
    inputs[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def index(rows):
    by_word = {r["word"]: r for r in rows}
    assert len(rows) == len(by_word)
    return by_word


def write(name, rows):
    with (out / name).open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


ref = index(
    read(
        "pilot-2026-10-17/data/evaluations/2026-10-21-fabian-short/working-reference-150.csv"
    )
    + read("review50-2026-10-31/review-responses.csv")
)
original = defaultdict(list)
for r in read("human-corrections-2026-11-02/simulation-restored.csv"):
    if r["word"] in ref:
        original[r["word"]].append(int(r["rarity_level"]))
assert (
    inputs["human-corrections-2026-11-02/simulation-restored.csv"]
    == "d52b8cdbfc0cfdd5d8184f68bf34d8660dcfbd49e20eebf6a1cdd2bb4b64d10d"
)
frequency = {}
frozen = defaultdict(set)
for r in read("offline-wordfreq-2026-10-24/export/scores.csv"):
    if r["word"] in ref:
        frequency[r["word"]] = bool(r["frequency"])
        frozen[r["word"]].add(int(r["rarity_level"]))
d1 = index(
    [
        r
        for r in read("omni-primitives-2026-10-30/comparison/predictions.csv")
        if r["experiment"] == "ro_score_fixed"
    ]
)
gpt = index(read("gpt-judge-2026-10-31/comparison/comparison.csv"))
qwen = index(read("qwen-judge-curated-2026-10-30/comparison/comparison.csv"))
risk = index(
    [r for r in read("omni-1000-2026-11-07/comparison/comparison.csv") if r["human"]]
)
assert (
    len(d1) == 150
    and d1.keys() == qwen.keys() == gpt.keys()
    and len(risk) == 50
    and ref.keys() == d1.keys() | risk.keys()
)
nem = index(
    [
        r
        for r in read("nemotron-prompts16-2026-12-20/results/predictions.csv")
        if r["prompt"] == "minimal" and r["arm"] == "available"
    ]
)
controls = index(read("nemotron-asymmetric-2026-12-22/results/predictions.csv"))
guard = index(read("nemotron-semantic255-2026-12-22/final/predictions.csv"))
assert (
    inputs["nemotron-semantic255-2026-12-22/final/predictions.csv"]
    == "dcef0e899e07a51f68c6c739a68a70b668342fc85900074dadf3a4f6bbaa8b26"
)
assert guard.keys() == controls.keys() == ref.keys() == nem.keys()
assert ref.keys().isdisjoint(
    r["word"] for r in read("nemotron-batch-2026-12-22/package/held.csv")
)
rechecked = index(
    read("nemotron-prompts16-2026-12-20/recheck60/results/predictions.csv")
)
for model in ("qwen", "gpt"):
    raw = index(read(f"1000-judges-2026-10-31/comparison-inputs/{model}.csv"))
    for w, z in risk.items():
        assert raw.get(w, {}).get("rarity_level", "") == z[model]
rows = []
for w, r in sorted(ref.items()):
    t = int(r["working_level"])
    group = 150 if w in d1 else 50
    c = controls[w]
    h = guard[w]
    for entry in (h, c, nem[w]):
        assert int(entry["truth"]) == t and int(entry["cohort"]) == group
    if group == 150:
        assert int(d1[w]["human"]) == t
        for j in (gpt[w], qwen[w]):
            assert (
                j["native_status"] == "scored"
                and int(j["human_level"]) == t
                and j["baseline_level"] == gpt[w]["baseline_level"]
            )
        ds, g, q, b = (
            d1[w]["level"],
            gpt[w]["judge_level"],
            qwen[w]["judge_level"],
            gpt[w]["baseline_level"],
        )
    else:
        z = risk[w]
        assert int(z["human"]) == t
        ds, g, q, b = z["score"], z["gpt"], z["qwen"], z["baseline"]
    (f,) = frozen[w]
    e = int(c["eligible"])
    assert h["baseline"] == c["baseline"] == nem[w]["baseline"] and h["a5"] == c["a5"]
    if e:
        assert f == int(b) == int(h["baseline"]) == 4
        m = int(c["minimal"])
        assert m == int(rechecked[w]["minimal"])
        hosts = int(c["hosts"])
        expected = 4
        if not c["missing_pos"] and c["spelling"] == "no_alt":
            if m <= 3 and hosts >= (5 if m == 3 else 2):
                expected = m
            if m == 4 and rechecked[w]["dictionary"] == "5" and hosts < 5:
                expected = 5
        assert int(h["a5"]) == expected
        assert h["guard3"] == h["a5"]
    else:
        assert h["baseline"] == h["guard3"] == c["minimal"]
    rows.append(
        dict(
            word=w,
            cohort=group,
            truth=t,
            eligible=e,
            original=min(original[w]),
            original_max=max(original[w]),
            oof=int(b),
            frozen=f,
            experiment=int(h["baseline"]),
            d1=int(ds),
            gpt=int(g),
            qwen=int(q) if q else None,
            minimal=int(nem[w]["score"]),
            routed=int(c["minimal"]),
            a5=int(h["a5"]),
            guard3=int(h["guard3"]),
            final_oof=int(h["guard3"]) if e else int(b),
            final_frozen=int(h["guard3"]) if e else f,
        )
    )
methods = list(rows[0])[4:]
assert sum(r["qwen"] is not None for r in rows) == 162
assert all(
    r[m] in range(1, 6) or (m == "qwen" and r[m] is None) for m in methods for r in rows
)
assert Counter(r["cohort"] for r in rows if r["eligible"]) == {150: 41, 50: 19}
stats = []
for cohort in (150, 50, 200):
    for scope in ("all", "qwen_common", "eligible"):
        for m in methods:
            s = [
                r
                for r in rows
                if cohort in (200, r["cohort"])
                and r[m] is not None
                and (scope != "qwen_common" or r["qwen"])
                and (scope != "eligible" or r["eligible"])
            ]
            if not s:
                continue
            base = "frozen" if m in ("frozen", "final_frozen") else "oof"
            err = [abs(r[m] - r["truth"]) for r in s]
            before = [abs(r[base] - r["truth"]) >= 2 for r in s]
            severe = sum(x >= 2 for x in err)
            fixed = sum(x and y < 2 for x, y in zip(before, err))
            added = sum(not x and y >= 2 for x, y in zip(before, err))
            assert severe == sum(before) - fixed + added
            cm = Counter((r["truth"], r[m]) for r in s)
            stats.append(
                dict(
                    cohort=cohort,
                    scope=scope,
                    method=m,
                    n=len(s),
                    severe=severe,
                    within1=round(100 * (1 - severe / len(s)), 2),
                    exact=err.count(0),
                    mae=round(sum(err) / len(s), 3),
                    vs=base,
                    fixed=fixed,
                    added=added,
                    true4=sum(r["truth"] == 4 for r in s),
                    correct4=cm[4, 4],
                    to5=cm[4, 5],
                    true5=sum(r["truth"] == 5 for r in s),
                    correct5=cm[5, 5],
                    to4=cm[5, 4],
                    false5=sum(r[m] == 5 and r["truth"] != 5 for r in s),
                    severe45=sum(
                        r["truth"] >= 4 and abs(r["truth"] - r[m]) >= 2 for r in s
                    ),
                )
            )
for r in rows:
    w = r["word"]
    r.update(
        has_frequency=int(frequency[w]),
        spelling=controls[w]["spelling"],
        hosts=controls[w]["hosts"],
        senses=controls[w]["senses"],
    )
pinned = Path(__file__).parent / "results/inputs.json"
if pinned.exists() and json.loads(pinned.read_text()) != inputs:
    raise ValueError("Archived sources changed")
out.mkdir(exist_ok=False)
write("predictions.csv", rows)
write("metrics.csv", stats)
write("remaining.csv", [r for r in rows if abs(r["truth"] - r["final_oof"]) >= 2])
(out / "inputs.json").write_text(json.dumps(inputs, indent=2) + "\n")
