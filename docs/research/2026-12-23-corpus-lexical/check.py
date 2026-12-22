"""Cross-check archived outputs, including sensitivity to disputed contexts."""

import csv
import runpy
import sys
from pathlib import Path

if not __debug__:
    raise RuntimeError("Assertions required")
work = Path(sys.argv[2])
out = Path(sys.argv[3])
d = runpy.run_path(str(Path(__file__).with_name("audit.py")))
verbal = d["verbal"]
for prefix in ["le-a ", "le‑a ", "s-au ", "am "]:
    assert verbal(prefix, True, "")
for prefix in ["a ", "usturoi ", "aveam "]:
    assert not verbal(prefix, True, "")
assert not verbal("le-a ", False, "")
assert verbal("", False, "VerbForm=Part")


def read(name):
    with (out / name).open(newline="") as f:
        return list(csv.DictReader(f))


focus = {r["word"]: r for r in read("focus.csv")}
assert len(focus) == 14
lex = [r for r in focus.values() if r["route"] != "corpus"]
assert len(lex) == 12
assert [r["word"] for r in lex if r["verbs"]] == ["descojit"]
assert sum(int(r["rejected"]) for r in lex) == 4
assert sum(int(r["eligible"]) for r in lex) == 4
assert sum(int(r["unresolved"]) for r in lex) == 16
for r in d["controls"]:
    if r["original_gate"] == "True":
        f = d["signals"][r["word"]]
        assert f["support"] and f["ppm"] >= 1
for stat in read("effects.csv"):
    changes = [
        r
        for r in read("changes.csv")
        if all(r[k] == stat[k] for k in ("cohort", "baseline", "rule"))
    ]
    assert len(changes) == int(stat["changed"]) == len({r["word"] for r in changes})
    assert sum(int(r["truth"]) <= 2 for r in changes) == int(stat["fixed"])
    assert sum(int(r["truth"]) == 5 for r in changes) == int(stat["added"])
    if stat["rule"] in ("clean_occurrence", "unique_extension"):
        fixed = {r["word"] for r in changes if int(r["truth"]) <= 2}
        assert fixed == (
            {"utilizabil", "împrejurare", "învinețire", "ghemuit"}
            if stat["cohort"] == "50"
            else set()
        )
        assert not any(r["word"] == "descojit" for r in changes)
        assert not fixed or {w for w in fixed if focus[w]["rejected"] == "0"} == {
            "împrejurare"
        }
print("Verified all policies and 24 original fragments")
for r in read("sensitivity.csv"):
    assert int(r["fixed"]) == int(
        r["cohort"] == "50" and r["diagnostic"] == "no_rejection"
    )
    assert int(r["added"]) == 0
