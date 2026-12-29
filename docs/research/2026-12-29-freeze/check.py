"""Reconcile by snapshot identity, independently reconstruct all pending request hashes."""

import csv, json, hashlib
from pathlib import Path
from collections import Counter
from classificator.loc6 import digest

if not __debug__:
    raise RuntimeError()
d = Path(__file__).parent
o = Path("build/loc6-frozen-v1")


def rows(p):
    with p.open() as f:
        yield from csv.DictReader(f)


def key(p):
    a = list(rows(p))
    b = {x["word_id"]: x for x in a}
    assert len(a) == len(b)
    return b


def score(p, policy, record):
    if (
        record["job"] in ("protected", "blocked")
        or record["policy"] not in ("base", "floor4")
        or int(record["same_word_pos"]) > 1
    ):
        return None
    assert len(p) == 5 and min(p) >= 0 and abs(sum(p) - 1) < 1e-6
    cost = [
        sum(x * policy["loss"][abs(k - j)] for j, x in enumerate(p)) + offset
        for k, offset in enumerate(policy["offsets"])
    ]
    level = cost.index(min(cost)) + 1
    return max(4, level) if record["policy"] == "floor4" else level


plan = key(o / "plan.csv")
snapshot = key(Path("build/rehearsal/inventory.csv"))
assert set(plan) == {i for i, r in snapshot.items() if r["status"] != "inactive"}
spec = json.loads((o / "policy.json").read_text())
assert spec["upload_allowed"] is False
template = json.loads((o / "template.json").read_text())
assert set(template) == {"questions", "model"}
protected = key(o / "protected.csv")
assert all(
    protected[i]["human_id"] == r["human"]
    for i, r in key(d.parent / "2026-12-28-variants/confirmed.csv").items()
)
history = {r["word"].lower() for r in rows(d.parent / "2026-12-28-variants/reference300.csv")}
explicit = set(key(d.parent / "2026-12-28-variants/confirmed.csv"))
assert set(protected) == explicit | {i for i, r in plan.items() if r["word"].lower() in history}
assert {r["word"].lower() for r in protected.values()} >= history
assert all(plan[i]["policy"] == "review" for i in ("285162", "307822"))
assert plan["284991"]["policy"] == "floor4"
prior = key(d.parent / "2026-12-29-combined/predictions.csv")
seen = set()
summary = Counter()
for file, job in [
    ("protected", "protected"),
    ("blocked", "blocked"),
    ("pending", "pending"),
    ("reused", "reuse"),
]:
    for r in rows(o / (file + ".csv")):
        i = r["word_id"]
        a = plan[i]
        assert i not in seen and a["job"] == job and a["request"] == r["request"]
        assert all(a[k] == snapshot[i][k] for k in ("identity", "revision", "word"))
        seen.add(i)
        if job == "pending":
            state = json.loads(r["state"])
            assert set(state) == {"word", "inventory_type", "evidence"}
            assert set(state["evidence"]) == (
                {"probe", "valid_pos", "senses"} if r["arm"] == "C" else {"probe", "valid_pos"}
            )
            assert (
                state["word"] == a["word"]
                and digest([i, r["arm"], dict(template, state=state)]) == r["request"]
            )
        if job == "reuse":
            p = [float(r["p" + str(j)]) for j in range(1, 6)]
            base = score(p, spec, dict(a, policy="base", same_word_pos=1))
            if i in prior:
                assert base == int(prior[i]["risk0.1"])
        release = score([1, 0, 0, 0, 0], spec, a)
        if (
            job in ("blocked", "protected")
            or a["policy"] in ("review", "retain", "ambiguous")
            or int(a["same_word_pos"]) > 1
        ):
            assert release is None
        elif a["policy"] == "floor4":
            assert release == 4
        summary[job, a["policy"], release is not None] += 1
assert seen == set(plan)
print(summary)
print("direct", sum(n for (job, k, t), n in summary.items() if t and job == "pending"))
print("distinct inputs", len({r["state"] for r in rows(o / "pending.csv")}))
pins = {
    name: hashlib.sha256((o / name).read_bytes()).hexdigest()
    for name in [
        "template.json",
        "policy.json",
        "plan.csv",
        "pending.csv",
        "protected.csv",
        "reused.csv",
        "blocked.csv",
        "competing.csv",
        "review.csv",
        "same-pos.csv",
        "gloss.csv",
    ]
}
pin = d / "manifest.json"
if not pin.exists():
    pin.write_text(json.dumps(pins, indent=2))
assert json.loads(pin.read_text()) == pins
batches = {"first": [], "deferred": []}
for row in rows(o / "pending.csv"):
    a = plan[row["word_id"]]
    name = "first" if score([1, 0, 0, 0, 0], spec, a) is not None else "deferred"
    batches[name].append(row)
for name, items in batches.items():
    with (o / (name + ".csv")).open("w") as f:
        wr = csv.DictWriter(f, list(items[0]), lineterminator="\n")
        wr.writeheader()
        wr.writerows(items)
assert [len(x) for x in batches.values()] == [78096, 5900]
for line in (d / "batches.sha256").read_text().splitlines():
    h, name = line.split()
    assert hashlib.sha256((o / name).read_bytes()).hexdigest() == h
for name in ("policy.json", "template.json"):
    assert (d / name).read_bytes() == (o / name).read_bytes()
