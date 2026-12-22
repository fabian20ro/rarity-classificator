"""Measure independent replacements, holding unrelated proposals fixed."""

import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

if not __debug__:
    raise RuntimeError("Assertions required")
work, out = map(Path, sys.argv[1:])
here = Path(__file__).resolve().parent
prior = here.parent / "2026-12-23-corpus-lexical/results"
controls = here.parent / "2026-12-23-controls-200/results"
pins = json.loads((work / "inputs.json").read_text())


def read(p):
    pins[p.name if p.parent == work else p.parent.parent.name + "/" + p.name] = (
        hashlib.sha256(p.read_bytes()).hexdigest()
    )
    with p.open(newline="") as f:
        return list(csv.DictReader(f))


def save(name, rows):
    with (out / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


targets = ["ghemuit", "muls", "utilizabil", "învinețire", "descojit"]
hits = read(work / "hits.csv")
new = {(r["word"], r["document"]): r for r in hits if r["status"] == "new"}
docs = {(r["word"], r["document"]): r["context"] for r in read(work / "docs.csv")}
assert new.keys() == docs.keys() and len(new) == len(
    {r["host_hash"] for r in new.values()}
)
examples = read(work / "examples.csv")
paths = read(controls / "paths.csv")
# All eligible paths in this subset are unrestricted adjectives or nouns.
allowed = defaultdict(set)
for p in paths:
    if p["word"] in targets and p["status"] == "candidate":
        assert p["source_ids"] and not p["restriction"]
        assert (p["model"], p["tags"]) in [
            ("A", "adjectiv"),
            ("N", "substantiv neutru"),
            ("F", "substantiv feminin"),
        ]
        allowed[p["word"], p["model"]].add(p["sense"])
rows = []
by_word = defaultdict(Counter)
for o, l in zip(read(work / "pos.csv"), read(work / "language.csv"), strict=True):
    assert all(o[k] == l[k] for k in ("word", "document", "offset"))
    w = o["word"]
    key = w, o["document"]
    text = docs[key]
    a = int(o["offset"])
    assert a == int(new[key]["offset"]) and text[a : a + len(w)] == w
    quality = l["whole"] == l["local"] == "ro" and not l["quality"]
    part = "VerbForm=Part" in o["morph"]
    model = {"ADJ": "A", "NOUN": "N"}.get(o["pos"])
    neuter = ("Number=Sing" in o["morph"] and "Gender=Masc" in o["morph"]) or (
        "Number=Plur" in o["morph"] and "Gender=Fem" in o["morph"]
    )
    ids = set()
    if quality and o["lemma"] == w and not part:
        if model == "A":
            ids.update(allowed[w, "A"])
        if model == "N":
            if neuter:
                ids.update(allowed[w, "N"])
            if "Gender=Fem" in o["morph"]:
                ids.update(allowed[w, "F"])
    by_word[w].update(ids)
    rows.append(
        dict(
            o,
            anchor=new[key]["anchor"],
            whole=l["whole"],
            local=l["local"],
            quality=l["quality"],
            part=int(part),
            after_de=int(bool(re.search(r"\bde\s+$", text[:a]))),
            candidate_ids="|".join(sorted(ids)),
        )
    )
assert len(rows) == len(new)
summary = []
confirmed = set()
for w in targets:
    sub = [r for r in rows if r["word"] == w]
    shared = [k for k, v in by_word[w].items() if v >= 2]
    if shared:
        confirmed.add(w)
    summary.append(
        dict(
            word=w,
            old_windows=sum(
                r["word"] == w and r["status"] == "old_document" for r in hits
            ),
            new_hosts=len(sub),
            part=sum(r["part"] for r in sub),
            eligible=sum(bool(r["candidate_ids"]) for r in sub),
            shared_ids="|".join(sorted(shared)),
            dictionary_examples=sum(r["word"] == w for r in examples),
        )
    )
# Only now join prior outcomes. No score change outside the four disputed proposals.
refs = read(controls / "controls.csv")
changes = read(prior / "changes.csv")
stats = []
for baseline in ["base", "frozen"]:
    proposed = {
        r["word"]
        for r in changes
        if r["rule"] == "clean_occurrence" and r["baseline"] == baseline
    }
    assert proposed.intersection(targets) == set(targets[:-1])
    for cohort in ["150", "50"]:
        batch = [r for r in refs if r["cohort"] == cohort]
        assert len(batch) == int(cohort)
        for rule, words in [
            ("current", set()),
            ("previous", proposed),
            (
                "replace_disputed",
                proposed - set(targets) | confirmed.intersection(proposed),
            ),
        ]:
            counts = Counter()
            for r in batch:
                truth, b = int(r["truth"]), int(r[baseline])
                p = 3 if r["word"] in words else b
                if b != p:
                    assert b == 4
                a, z = abs(b - truth), abs(p - truth)
                counts.update(
                    changed=int(b != p),
                    severe=int(z >= 2),
                    fixed=int(a >= 2 > z),
                    added=int(z >= 2 > a),
                    exact=int(z == 0),
                    closer=int(z < a),
                    worse=int(z > a),
                )
            stats.append(dict(baseline=baseline, cohort=cohort, rule=rule, **counts))
pin = here / "results/inputs.json"
if pin.exists():
    assert pins == json.loads(pin.read_text())
out.mkdir(exist_ok=True)
for name, data in [
    ("hits", hits),
    ("occurrences", rows),
    ("dictionary", examples),
    ("coverage", summary),
    ("effects", stats),
]:
    save(name + ".csv", data)
(out / "inputs.json").write_text(json.dumps(pins, indent=2, sort_keys=True) + "\n")
