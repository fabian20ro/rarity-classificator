"""Paired fragment decisions. Hold the audit labels out until after filtering."""

import csv
import hashlib
import sys
from collections import Counter, defaultdict
from pathlib import Path

import spacy
from grammar import prose_ok, risks
from lexical_match import matches
from syntax import assess, retain

from classificator.evaluation.definition_frequency import TOKEN

if not __debug__:
    raise RuntimeError("Assertions required")
archive, out = map(Path, sys.argv[1:])
work = archive / "recover-200-2026-12-23"
prior = Path(__file__).resolve().parents[1] / "2026-12-23-controls-200/results"


def read(p, pin):
    assert hashlib.sha256(p.read_bytes()).hexdigest() == pin, p
    with p.open(newline="") as f:
        return list(csv.DictReader(f))


def save(name, rows):
    with (out / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


docs = read(
    work / "docs.csv",
    "97775fed38687f4ab6f6aee3e6884f2697175ca9d99d79974456211dc98d837c",
)
obs = read(
    work / "occurrences.csv",
    "725fcfccc7bc52197ec616c17f8ccb1c00732ccf752c010a7117292bb26f05e6",
)
verbs = {
    r["word"]
    for r in read(
        work / "participles.csv",
        "177b8ecd097e18fe5fea0bf3f13ebd13d9c992d6c822e7b2dd9ddeb852744ef7",
    )
}
paths = defaultdict(list)
for p in read(
    prior / "paths.csv",
    "c67d32608a18c9283b4559dd81ad096be1f31e47e8837611d7fcccb29aaf1a5b",
):
    for doc in p["documents"].split("|"):
        if doc:
            paths[p["word"], doc].append(p)
counts = Counter((o["word"], o["document"]) for o in obs)
assert len({(o["word"], o["document"], o["offset"]) for o in obs}) == len(obs)
assert all(
    counts[key] == 1
    for key, ps in paths.items()
    if any(p["status"] == "phrase" for p in ps)
)
nlp = spacy.load("ro_core_news_sm", exclude=["ner"])
assert nlp.meta["version"] == "3.7.0"
parsed = {
    (r["word"], r["document"]): doc
    for r, doc in zip(docs, nlp.pipe(r["context"] for r in docs), strict=True)
}
assert len(parsed) == len(docs) == 321 and len(obs) == 335
records = []
groups = defaultdict(list)
rules = ["prose", "screen", "uncoordinated", "positive"]
for o in obs:
    w = o["word"]
    key = w, o["document"]
    doc = parsed[key]
    a = int(o["offset"])
    assert doc.text[a : a + len(w)] == w
    t = next((x for x in doc if x.idx == a and x.text == w), None)
    aligned = t is not None
    if aligned:
        assert (t.pos_, t.lemma_, str(t.morph)) == (o["pos"], o["lemma"], o["morph"])
        features = assess(t, w in verbs)
    else:
        assert not o["pos"]
        features = dict(
            dependency="",
            head_pos="",
            relation="unknown",
            agreement="unknown",
            serial=0,
            coordinated=0,
        )
    exact = any(m.start() == a and m.group() == w for m in TOKEN.finditer(doc.text))
    ids = {
        p["sense"]
        for p in paths[key]
        if matches(o, p["model"], p["restriction"], set(p["tags"].split("|")))
    }
    part, sup = risks(doc.text[:a], o["morph"], w in verbs)
    r = dict(
        word=w,
        document=key[1],
        offset=a,
        pos=o["pos"],
        excluded=int(not aligned or not exact),
        candidates="|".join(sorted(ids)),
        part=str(int(part)),
        supine_risk=str(int(sup)),
        prose=str(int(prose_ok(doc.text, a, w))),
        **features,
    )
    flags = {rule: int(retain(r, rule)) for rule in rules}
    flags["conflict_only"] = int(flags["prose"] and r["agreement"] != "conflict")
    flags["serial_only"] = int(flags["prose"] and not r["serial"])
    flags["positive_keep_coord"] = int(
        flags["screen"] and r["agreement"] in ("agree", "nominal")
    )
    flags["positive_keep_verbs"] = int(
        flags["positive"] or (flags["uncoordinated"] and o["pos"] == "VERB")
    )
    records.append(dict(r, text_ok=r["prose"], **flags))
    groups[key].append(flags)
assert groups.keys() == parsed.keys()
decisions = {
    key: {k: max(x[k] for x in group) for k in group[0]}
    for key, group in groups.items()
}
rule_names = list(next(iter(decisions.values())))
cohorts = {
    r["word"]: r["cohort"]
    for r in read(
        prior / "controls.csv",
        "7934efb88c992d33bc50cd19a9ca220d5efd7523cb273d2ed3adc379712a736a",
    )
}
audit = read(
    archive / "usage-evidence-2026-11-08/package/contexts.csv",
    "d56ea71ab8b125f879e9e4341c8146c12eca43acec09ffd16dd7f21882d4d72f",
)
rows = []
for r in audit:
    w = r["word"]
    key = w, r["document_sha256"]
    assert parsed[key].text == r["context"]
    rows.append(
        dict(
            cohort=cohorts[w],
            word=w,
            context_id=r["context_id"],
            document=key[1],
            audit=r["decision"],
            **decisions.pop(key),
        )
    )
assert not decisions and len({r["context_id"] for r in rows}) == 321
stats = []
for c in ["150", "50"]:
    batch = [r for r in rows if r["cohort"] == c]
    assert len(batch) == (242 if c == "150" else 79)
    total = Counter(r["audit"] for r in batch)
    assert set(total) == {"eligible", "rejected", "unresolved"}
    for k in rule_names:
        kept = Counter(r["audit"] for r in batch if r[k])
        dropped = Counter(r["audit"] for r in batch if r["prose"] and not r[k])
        assert all(r[k] <= r["prose"] for r in batch)
        stats.append(
            dict(
                cohort=c,
                rule=k,
                fragments=len(batch),
                eligible=total["eligible"],
                rejected=total["rejected"],
                unresolved=total["unresolved"],
                correct=kept["eligible"],
                false=kept["rejected"],
                unknown=kept["unresolved"],
                false_removed=dropped["rejected"],
                correct_lost=dropped["eligible"],
                unknown_removed=dropped["unresolved"],
            )
        )
out.mkdir(exist_ok=True)
save("occurrences.csv", records)
save("fragments.csv", rows)
save("metrics.csv", stats)
