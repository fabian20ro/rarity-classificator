"""Reconcile disjoint samples, frozen transfer ledgers and all paired effects."""

import csv
import sys
from pathlib import Path

if not __debug__:
    raise RuntimeError("Assertions required")
folder = Path(sys.argv[1])


def read(name):
    with (folder / name).open(newline="") as f:
        return list(csv.DictReader(f))


ledgers = read("transfer.csv")
assert len(ledgers) == 2 and all(r["overlap_groups"] == "0" for r in ledgers)
assert (
    sum(int(r["received"]) for r in ledgers)
    <= sum(int(r["charged"]) for r in ledgers)
    <= 960 << 20
)
rows = read("occurrences.csv")
coverage = read("coverage.csv")
assert len(coverage) == 80
assert {
    r["part"] for r in rows if r["word"] == "descojit" and r["seed"] == "20261026"
} == {"0", "1"}
assert any(r["word"] == "muls" and r["supine_risk"] == "1" for r in rows)
original_hosts = {o["host_hash"] for o in rows if o["seed"] == "20261026"}
for r in coverage:
    own = [
        o
        for o in rows
        if o["word"] == r["word"]
        and (
            r["seed"] in ("both", o["seed"])
            or (
                r["seed"] == "new_hosts_only"
                and o["seed"] == "20261223"
                and o["host_hash"] not in original_hosts
            )
        )
        and not o["excluded"]
    ]
    if r["rule"] != "surface":
        own = [o for o in own if o["part"] == "0"]
    if r["rule"] in ("strict", "prose"):
        own = [o for o in own if o["supine_risk"] == "0"]
    if r["rule"] == "prose":
        own = [o for o in own if o["prose"] == "1"]
    own = [o for o in own if o["candidates"]]
    assert len({o["host_hash"] for o in own}) == int(r["accepted_hosts"])
    assert len({o["document"] for o in own}) == int(r["accepted"])
    pairs = {(k, o["host_hash"]) for o in own for k in o["candidates"].split("|")}
    assert {k for k, h in pairs if any(k == j and h != g for j, g in pairs)} == set(
        filter(None, r["shared_ids"].split("|"))
    )
for e in read("effects.csv"):
    if e["rule"] in ("current", "previous"):
        continue
    hits = {
        r["word"]
        for r in coverage
        if r["seed"] == e["seed"] and r["rule"] == e["rule"] and r["shared_ids"]
    }
    if e["cohort"] == "50":
        assert int(e["severe"]) == 6 - len(
            hits & {"ghemuit", "învinețire", "utilizabil"}
        )
        assert int(e["exact"]) == 19 + int("muls" in hits)
    else:
        assert int(e["severe"]) == (9 if e["baseline"] == "base" else 8)
print("Verified ledger, distinct-host support and paired comparisons.")
