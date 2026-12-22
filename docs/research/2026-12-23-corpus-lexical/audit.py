"""Offline 4→3 ablations. Keep archived judgments outside the routing function."""

import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

if not __debug__:
    raise RuntimeError("Assertions required")
root, work, out = map(Path, sys.argv[1:])
here = Path(__file__).resolve().parent
prior = here.parent / "2026-12-23-controls-200/results"
pins = {}


def read(path):
    pins[
        path.name if path.parent == work else path.parent.parent.name + "/" + path.name
    ] = hashlib.sha256(path.read_bytes()).hexdigest()
    with path.open(newline="") as stream:
        yield from csv.DictReader(stream)


def save(name, rows):
    with (out / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


forms = {r["word"]: r for r in read(prior / "forms.csv")}


def counts(path, *fields):
    d = {}
    for r in read(root / path):
        if r["word"] in forms:
            v = tuple(int(r[k]) for k in fields)
            assert d.setdefault(r["word"], v) == v
    assert d.keys() == forms.keys()
    return d


fw = counts("fineweb-2026-10-26/source/frequencies.csv", "host_count")
co = counts("corola-2026-10-28/source/frequencies.csv", "count", "token_total")
alt = counts(
    "nemotron-coverage-2026-12-18/results/inventory.csv",
    "inventory_alt",
    "wordfreq_alt",
)
verbs = defaultdict(set)
for r in read(work / "participles.csv"):
    verbs[r["word"]].add(r["verb"])
docs = {(r["word"], r["document"]): r["context"] for r in read(work / "docs.csv")}
# Clitic + perfect auxiliary, or standalone finite auxiliary. Do not equate bare "a" with an auxiliary.
aux = re.compile(
    r"(?<!\w)(?:(?:m|te|s|ne|v|l|le|i|mi|ți|și|ni|vi|li)[-‐‑](?:am|ai|a|ați|au)|am|ai|ați|au)\s+$",
    re.I,
)


def verbal(prefix, participle, morph):
    return "VerbForm=Part" in morph or bool(participle and aux.search(prefix))


observations = defaultdict(list)
for o, l in zip(read(work / "pos.csv"), read(work / "language.csv"), strict=True):
    assert all(o[k] == l[k] for k in ["word", "document", "offset"])
    w = o["word"]
    text = docs[w, o["document"]]
    a = int(o["offset"])
    assert text[a : a + len(w)] == w
    quality = l["whole"] == l["local"] == "ro" and not l["quality"]
    observations[w].append(
        dict(
            word=w,
            document=o["document"],
            offset=a,
            pos=o["pos"],
            lemma=o["lemma"],
            morph=o["morph"],
            language=l["local"],
            flags=l["quality"],
            clean=int(quality),
            verbal=int(verbal(text[:a], verbs[w], o["morph"])),
        )
    )


def features(w):
    f = forms[w]
    n, size = co[w]
    rs = observations[w]
    return dict(
        word=w,
        hosts=fw[w][0],
        ppm=round(n * 1e6 / size, 5),
        support=fw[w][0] >= 5 and not any(alt[w]) and 10_000_000 * n >= size,
        unique=int(f["shared"]) == 1,
        lexical=bool(int(f["shared"]) or f["phrase_ids"]),
        verbs="|".join(sorted(verbs[w])),
        verbal=any(o["verbal"] for o in rs),
        clean_pair=len({o["document"] for o in rs if o["clean"]}) == 2
        and all(o["clean"] for o in rs),
    )


signals = {w: features(w) for w in forms}


def routes(f, corpus):
    lex = f["lexical"]
    either = corpus or lex
    safe = not f["verbal"]
    return dict(
        current=False,
        corpus=corpus,
        lexical=lex,
        intersection=corpus and lex,
        either=either,
        no_participle=either and not f["verbs"],
        surface=either and f["clean_pair"],
        occurrence=either and safe,
        clean_occurrence=either and safe and f["clean_pair"],
        unique_extension=corpus or (f["unique"] and safe and f["clean_pair"]),
        supported_extension=corpus
        or (lex and safe and f["clean_pair"] and f["support"]),
    )


# Only use the pre-existing frozen corpus gate, not the human ratings.
controls = list(read(prior / "controls.csv"))
assert (
    len(controls) == len(forms) == 200 and {r["word"] for r in controls} == forms.keys()
)
decisions = {
    r["word"]: routes(signals[r["word"]], r["original_gate"] == "True")
    for r in controls
}
audit = {
    (r["word"], r["document_sha256"]): r
    for r in read(root / "usage-evidence-2026-11-08/package/contexts.csv")
}
assert len(docs) == len(audit) == 321 and all(
    audit[k]["context"] == text for k, text in docs.items()
)
old = {
    r["word"]
    for r in read(prior / "changes.csv")
    if r["baseline"] == "base" and r["rule"] == "union"
}
focus = []
details = []
effects = []
changes = []
for r in controls:
    w = r["word"]
    if w in old or r["original_gate"] == "True":
        focus.append(
            dict(
                signals[w],
                route=(
                    "both"
                    if w in old and r["original_gate"] == "True"
                    else "lexical" if w in old else "corpus"
                ),
                cohort=r["cohort"],
                truth=r["truth"],
                eligible=r["eligible"],
                rejected=r["rejected"],
                unresolved=r["unresolved"],
            )
        )
        for o in observations[w]:
            details.append(dict(o, prior_audit=audit[w, o["document"]]["decision"]))
for cohort in ["150", "50"]:
    batch = [r for r in controls if r["cohort"] == cohort]
    assert len(batch) == int(cohort)
    for base in ["base", "frozen"]:
        for rule in next(iter(decisions.values())):
            stat = Counter()
            for r in batch:
                w = r["word"]
                b, t = int(r[base]), int(r["truth"])
                p = 3 if b == 4 and r["absent"] == "True" and decisions[w][rule] else b
                a, z = abs(b - t), abs(p - t)
                stat.update(
                    changed=int(b != p),
                    before=int(a >= 2),
                    after=int(z >= 2),
                    fixed=int(a >= 2 > z),
                    added=int(z >= 2 > a),
                    closer=int(z < a),
                    worse=int(z > a),
                    exact_lost=int(a == 0 < z),
                    exact_gain=int(z == 0 < a),
                    rejected_pair_changes=int(p != b and int(r["rejected"]) > 0),
                )
                if b != p:
                    changes.append(
                        dict(
                            cohort=cohort,
                            baseline=base,
                            rule=rule,
                            word=w,
                            truth=t,
                            before=b,
                            after=p,
                        )
                    )
            assert stat["after"] == stat["before"] - stat["fixed"] + stat["added"]
            effects.append(dict(cohort=cohort, baseline=base, rule=rule, **stat))
assert len(old) == 12 and old == {
    r["word"] for r in changes if r["baseline"] == "base" and r["rule"] == "lexical"
}
assert len(pins) == 11
pin = here / "results/inputs.json"
if pin.exists():
    assert pins == json.loads(pin.read_text())
out.mkdir(exist_ok=True)
for name, rows in [
    ("effects", effects),
    ("changes", changes),
    ("focus", focus),
    ("occurrences", details),
]:
    save(name + ".csv", rows)
(out / "inputs.json").write_text(json.dumps(pins, sort_keys=True, indent=2) + "\n")

# Post-hoc sensitivity only. These judgments are unavailable on new forms.
verdict = defaultdict(Counter)
for (word, document), row in audit.items():
    verdict[word][row["decision"]] += 1
sensitivity = []
for s in effects:
    if s["rule"] not in ("clean_occurrence", "unique_extension"):
        continue
    for condition in ["no_rejection", "both_eligible"]:
        selected = [
            c
            for c in changes
            if all(c[k] == s[k] for k in ("baseline", "cohort", "rule"))
            and (
                not verdict[c["word"]]["rejected"]
                if condition == "no_rejection"
                else verdict[c["word"]]["eligible"] == 2
            )
        ]
        fixed = sum(c["truth"] <= 2 for c in selected)
        added = sum(c["truth"] == 5 for c in selected)
        sensitivity.append(
            dict(
                baseline=s["baseline"],
                cohort=s["cohort"],
                rule=s["rule"],
                diagnostic=condition,
                changed=len(selected),
                before=s["before"],
                after=s["before"] - fixed + added,
                fixed=fixed,
                added=added,
                exact_lost=sum(c["truth"] == 4 for c in selected),
                exact_gain=sum(c["truth"] == 3 for c in selected),
            )
        )
save("sensitivity.csv", sensitivity)
