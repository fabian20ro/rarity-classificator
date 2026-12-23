"""Archived rarity scores only, no inference."""

import csv
import hashlib
import json
import runpy
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

if not __debug__:
    raise RuntimeError("Assertions required")
root, out = map(Path, sys.argv[1:])
here = Path(__file__).resolve().parents[1]


def replay():
    args = sys.argv
    prior = here / "2026-12-23-ppm"
    with TemporaryDirectory() as tmp:
        try:
            sys.argv = [str(prior / "run.py"), str(root), tmp]
            state = runpy.run_path(sys.argv[0])
        finally:
            sys.argv = args
        for p in (prior / "results").glob("*.csv"):
            assert p.read_bytes() == (Path(tmp) / p.name).read_bytes()
    return {
        w: state["data"][w]
        for w in sorted(state["auto"] - state["held"])
        if state["passes"](state["data"][w], "fineweb", 1)
    }


forms = replay()
assert len(forms) == 1605


def index(name, pin):
    p = root / name
    assert hashlib.sha256(p.read_bytes()).hexdigest() == pin, name
    with p.open(newline="") as f:
        rows = list(csv.DictReader(f))
    data = {r["word"]: r for r in rows}
    assert len(data) == len(rows)
    return data


serial = "nemotron-serial-2026-12-20/"
priority = "nemotron-prompts16-2026-12-20/recheck60/priority/"
inventory = index(
    "nemotron-coverage-2026-12-18/results/inventory.csv",
    "a3dc7b0c8bdadae8f15c63567b52751d6b571fd9d9117c3cfcbf289ff1522354",
)
ledger = index(
    serial + "staged/ledger.csv",
    "32637e659eb5c9c3c3eec3e111342f4a631698651e1cd7e1dc12eb4eb7d934a4",
)
sources = {
    "serial": index(
        serial + "campaign/scores.csv",
        "52e6fe251c1a334138264f09cd07a8750f1ee992f7fde4510a2177d360ac832d",
    ),
    "strict": index(
        "nemotron-strict-2026-12-18/results/predictions.csv",
        "29cef0a10a5800482392fd98dcee5d91b81c48bf00c3fa5416b7ee251dc5138a",
    ),
    "minimal": index(
        priority + "minimal/campaign/scores.csv",
        "c9a26698702652abe7020c53a4cf09d8ad8416b68b569a815c2de43e74aa6232",
    ),
    "dictionary": index(
        priority + "dictionary/campaign/scores.csv",
        "cd66fd106c7d008a0bb170149df1cc4fbfce3d11e80f5316331a254fab310328",
    ),
}
judges = index(
    "omni-1000-2026-11-07/comparison/comparison.csv",
    "eb66d8ba71c57de898fe65449dbf607ff6f15590d2a95f36dd138ae4ff9dbff6",
)
gpt = index(
    "1000-judges-2026-10-31/comparison-inputs/gpt.csv",
    "6ede5fc409fe2a0fdd4ab39c5793fab791bcc6142a0b925fc973d3da1dc0a9be",
)
queues = {
    "serial": ledger,
    "minimal": index(
        priority + "minimal/inputs/ledger.csv",
        "1a3cdc273877d8a0ec2da9c0e9e49c88b8830d76a07d066aae118408fc0e6d9c",
    ),
    "dictionary": index(
        priority + "dictionary/inputs/ledger.csv",
        "60c8cf46bf1937c78015b60ed31a5023edd8c97d1b327adfcb0c6a2b05da375f",
    ),
    "strict": index(
        "nemotron-strict-2026-12-18/final/first.csv",
        "c8802f12c50d08b8ce34c29c69486cf6ce3ba0f781dc4a21d9b5cce1777363ca",
    ),
}
native = runpy.run_path(str(here / "2026-12-18-nemotron-strict-run/run.py"))


def verify(folder, w, key, score, tokens, record=""):
    p = root / folder / "campaign/responses" / (key + ".json")
    raw = p.read_bytes()
    if record:
        assert hashlib.sha256(raw).hexdigest() == record
    payload = json.loads(raw)
    q = payload["request"]
    assert native["digest"](q) == key and q["state"]["word"] == w
    resp = payload["response"]
    assert native["validate"](q, resp, int(tokens)) == int(score)
    return resp["answers"]["ro_score"]["probabilities"]["4"]


rows = []
for w, r in forms.items():
    ids = set(inventory[w]["word_ids"].split("|"))
    assert inventory[w]["archive"] == "neither" and not r["wordfreq"]
    values = dict(
        serial="",
        defined="",
        control="",
        minimal="",
        dictionary="",
        gpt="",
        score="",
        choice="",
        noul="",
    )
    probs = {}
    for arm, idx in sources.items():
        if w not in idx:
            continue
        row = idx[w]
        assert set(row["word_ids"].split("|")) == ids
        if arm == "strict":
            for key in ("defined", "control"):
                if row[key]:
                    assert queues[arm][w][key] == row[key + "_request"]
                    values[key] = int(row[key])
                    probs[key] = verify(
                        "nemotron-strict-2026-12-18",
                        w,
                        row[key + "_request"],
                        row[key],
                        queues[arm][w][key + "_tokens"],
                        row[key + "_record"],
                    )
            continue
        folder = serial if arm == "serial" else priority + arm
        assert queues[arm][w]["request"] == row["request"]
        if arm != "serial":
            assert r[arm] == int(row["level"])
        values[arm] = int(row["level"])
        probs[arm] = verify(
            folder, w, row["request"], row["level"], queues[arm][w]["tokens"]
        )
    if ledger[w]["status"] == "cached":
        assert (
            values["control"]
            and sources["strict"][w]["control_request"] == ledger[w]["request"]
            and not values["serial"]
        )
    assert bool(values["minimal"]) == bool(r["minimal"]) and bool(
        values["dictionary"]
    ) == bool(r["dictionary"])
    if w in judges:
        j = judges[w]
        assert (
            j["word_id"] in ids
            and gpt[w]["rarity_level"] == j["gpt"]
            and not j["human"]
        )
        for k in ("gpt", "score", "choice", "noul"):
            values[k] = int(j[k])
    assert (w in judges) == (w in gpt)
    scores = [x for x in values.values() if x]
    n5 = any(values[k] == 5 for k in probs)
    rows.append(
        dict(
            word=w,
            route=r["route"],
            hosts=r["hosts"],
            **values,
            nemotron=int(bool(probs)),
            nemotron5=int(n5),
            n5_sources="|".join(k for k, v in values.items() if v == 5),
            max_nemotron_p5=max(probs.values(), default=""),
            status=(
                "no_score"
                if not scores
                else (
                    "flag5"
                    if 5 in scores
                    else "only_low" if max(scores) <= 3 else "includes4"
                )
            ),
        )
    )


def save(name, rs):
    with (out / name).open("x", newline="") as f:
        writer = csv.DictWriter(f, rs[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rs)


out.mkdir(exist_ok=True)
save("forms.csv", rows)
stats = []
for key in values:
    c = Counter(r[key] for r in rows if r[key])
    stats.append(
        dict(
            source=key, covered=sum(c.values()), **{f"L{i}": c[i] for i in range(1, 6)}
        )
    )
save("coverage.csv", stats)
print(
    Counter(r["status"] for r in rows),
    Counter((r["nemotron"], bool(r["gpt"]), r["nemotron5"]) for r in rows),
)
print(Counter(r["n5_sources"] for r in rows))
print(Counter((r["status"], r["route"]) for r in rows))

ref = index(
    "nemotron-prompts16-2026-12-20/recheck60/results/predictions.csv",
    "090a4f82c120696ac34df56935f7d294a1802140a1ae094e68a8557c375adaf0",
)
eligible = [r for r in ref.values() if r["source"] != "baseline"]
assert len(eligible) == 60 and not forms.keys() & ref.keys()
summary = []
for group in ("150", "50", "all"):
    sample = [r for r in eligible if group == "all" or r["cohort"] == group]
    for mode in ("paired", "routed"):

        def flagged(r):
            return r["minimal"] == "5" or (
                (mode == "paired" or r["minimal"] == "4") and r["dictionary"] == "5"
            )

        signals = [r for r in sample if flagged(r)]
        summary.append(
            dict(
                group=group,
                mode=mode,
                n=len(sample),
                true5=sum(r["truth"] == "5" for r in sample),
                signals=len(signals),
                correct5=sum(r["truth"] == "5" for r in signals),
                missed5=sum(r["truth"] == "5" and not flagged(r) for r in sample),
            )
        )
save("controls.csv", summary)
save("flags.csv", [r for r in rows if r["status"] == "flag5"])
save(
    "groups.csv",
    [
        dict(
            status=k,
            n=len(rs),
            nemotron=sum(r["nemotron"] for r in rs),
            gpt_d1=sum(bool(r["gpt"]) for r in rs),
            all_three=sum(bool(r["gpt"]) and r["nemotron"] for r in rs),
            blocked_spelling_pos=sum(r["route"] == "hold_spelling_or_pos" for r in rs),
        )
        for k in ("no_score", "flag5", "includes4", "only_low")
        for rs in [[r for r in rows if r["status"] == k]]
    ],
)
