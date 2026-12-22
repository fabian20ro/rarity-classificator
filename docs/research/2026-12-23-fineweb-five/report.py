"""Frozen out-of-sample sensitivity. No audit decisions or ratings in filtering."""

import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from grammar import risks

from classificator.evaluation.definition_frequency import TOKEN

if not __debug__:
    raise RuntimeError("Assertions required")
work, out = map(Path, sys.argv[1:])
here = Path(__file__).resolve().parent


def read(p):
    with p.open(newline="") as stream:
        return list(csv.DictReader(stream))


def save(name, rows):
    with (out / name).open("w", newline="") as stream:
        writer = csv.DictWriter(stream, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def ref(name, file):
    return read(here.parent / ("2026-12-23-" + name) / "results" / file)


targets = ["ghemuit", "muls", "utilizabil", "învinețire", "descojit"]
verbs = {
    r["word"]: r["verbs"]
    for r in ref("corpus-lexical", "focus.csv")
    if r["word"] in targets
}
allowed = defaultdict(set)
for p in ref("controls-200", "paths.csv"):
    if p["word"] in targets and p["status"] == "candidate":
        assert p["source_ids"] and not p["restriction"]
        assert (p["model"], p["tags"]) in [
            ("A", "adjectiv"),
            ("N", "substantiv neutru"),
            ("F", "substantiv feminin"),
        ]
        allowed[p["word"], p["model"]].add(p["sense"])
docs = {(d["word"], d["document"]): d for d in read(work / "docs.csv")}
records = []
for o, l in zip(read(work / "pos.csv"), read(work / "language.csv"), strict=True):
    assert all(o[k] == l[k] for k in ("word", "document", "offset"))
    w = o["word"]
    d = docs[w, o["document"]]
    text = d["context"]
    a = int(o["offset"])
    assert text[a : a + len(w)] == w
    exact = any(m.start() == a and m.group() == w for m in TOKEN.finditer(text))
    part, sup = risks(text[:a], o["morph"], verbs[w])
    quality = l["whole"] == l["local"] == "ro" and not l["quality"]
    morph = o["morph"]
    ids = set()
    if exact and quality and o["lemma"] == w:
        if o["pos"] == "ADJ":
            ids.update(allowed[w, "A"])
        if o["pos"] == "NOUN":
            if "Gender=Fem" in morph:
                ids.update(allowed[w, "F"])
            if ("Number=Sing" in morph and "Gender=Masc" in morph) or (
                "Number=Plur" in morph and "Gender=Fem" in morph
            ):
                ids.update(allowed[w, "N"])
    # Sensitivity only, computed without gold labels. Require diacritics
    # outside the target, no immediate repetitions and no selected spam markers.
    outside = text[:a] + " " + text[a + len(w) :]
    prose = (
        bool(re.search("[ăâîșț]", outside))
        and not re.search(r"\b(\w+)\s+\1\b", text)
        and not re.search(r"\b(?:porn\w*|xxx|sex\w*|video|watch|download)\b", text)
    )
    records.append(
        dict(
            o,
            seed=d["seed"],
            host_hash=d["host"],
            excluded=d["reason"],
            prose=int(prose),
            exact=int(exact),
            quality=int(quality),
            part=int(part),
            supine_risk=int(sup),
            candidates="|".join(sorted(ids)),
        )
    )
assert {(r["word"], r["document"]) for r in records} == docs.keys()
original_hosts = {r["host_hash"] for r in records if r["seed"] == "20261026"}
summary = []
pairs = {}
for seed in ["20261026", "20261223", "both", "new_hosts_only"]:
    for w in targets:
        all_rows = [
            r
            for r in records
            if r["word"] == w
            and (
                seed in ("both", r["seed"])
                or (
                    seed == "new_hosts_only"
                    and r["seed"] == "20261223"
                    and r["host_hash"] not in original_hosts
                )
            )
        ]
        fresh = [r for r in all_rows if not r["excluded"]]

        def count(rows):
            return len({r["document"] for r in rows})

        for rule in ["surface", "part", "strict", "prose"]:
            accepted = [
                r
                for r in fresh
                if r["candidates"]
                and (rule == "surface" or not r["part"])
                and (rule not in ("strict", "prose") or not r["supine_risk"])
                and (rule != "prose" or r["prose"])
            ]
            supported = defaultdict(set)
            for r in accepted:
                for k in r["candidates"].split("|"):
                    supported[k].add(r["host_hash"])
            shared = sorted(k for k, h in supported.items() if len(h) >= 2)
            pairs[seed, rule, w] = bool(shared)
            summary.append(
                dict(
                    seed=seed,
                    rule=rule,
                    word=w,
                    documents=count(all_rows),
                    fresh=count(fresh),
                    fresh_hosts=len({r["host_hash"] for r in fresh}),
                    part=count(r for r in fresh if r["part"]),
                    supine_risk=count(r for r in fresh if r["supine_risk"]),
                    clean=count(r for r in fresh if r["quality"]),
                    accepted=count(accepted),
                    accepted_hosts=len({r["host_hash"] for r in accepted}),
                    shared_ids="|".join(shared),
                )
            )
refs = ref("controls-200", "controls.csv")
proposals = ref("corpus-lexical", "changes.csv")
effects = []
for baseline in ["base", "frozen"]:
    prior = {
        r["word"]
        for r in proposals
        if r["baseline"] == baseline and r["rule"] == "clean_occurrence"
    }
    assert prior.intersection(targets) == set(targets[:-1])
    for cohort in ["150", "50"]:
        batch = [r for r in refs if r["cohort"] == cohort]
        assert len(batch) == int(cohort)
        for seed in ["20261026", "20261223", "both", "new_hosts_only"]:
            for rule in ["current", "previous", "surface", "part", "strict", "prose"]:
                active = (
                    set()
                    if rule == "current"
                    else (
                        prior
                        if rule == "previous"
                        else {
                            w for w in prior if w not in targets or pairs[seed, rule, w]
                        }
                    )
                )
                stats = Counter()
                for r in batch:
                    w = r["word"]
                    truth, b = int(r["truth"]), int(r[baseline])
                    p = 3 if w in active else b
                    a, z = abs(b - truth), abs(p - truth)
                    stats.update(
                        changed=int(b != p),
                        severe=int(z >= 2),
                        fixed=int(a >= 2 > z),
                        added=int(z >= 2 > a),
                        exact=int(z == 0),
                    )
                effects.append(
                    dict(
                        baseline=baseline, cohort=cohort, seed=seed, rule=rule, **stats
                    )
                )
out.mkdir(exist_ok=True)
save("coverage.csv", summary)
save("occurrences.csv", records)
save("effects.csv", effects)
save("transfer.csv", read(work / "transfer.csv"))
