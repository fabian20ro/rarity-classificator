"""Reparse frozen documents locally and aggregate evidence by distinct host and sense."""

import csv
import hashlib
import sys
from collections import Counter, defaultdict
from pathlib import Path

import spacy
from syntax import assess

if not __debug__:
    raise RuntimeError("Assertions required")
work, out = map(Path, sys.argv[1:])
root = Path(__file__).resolve().parents[1]


def read(path, sha=None):
    if sha:
        assert hashlib.sha256(path.read_bytes()).hexdigest() == sha
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def saved(folder, name, sha=None):
    return read(root / ("2026-12-23-" + folder) / "results" / name, sha)


def save(name, rows):
    with (out / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


docs = read(
    work / "docs.csv",
    "1a5dd781dd71079927a6f55d9f8bcec60487a914cc7f0ca3585f8ee5167dd725",
)
obs = saved(
    "fineweb-five",
    "occurrences.csv",
    "e0292f7c524ef2279cfc246099e5724d3d753f46202e2b65fea1dbb210b5aaea",
)
nlp = spacy.load("ro_core_news_sm", exclude=["ner"])
assert nlp.meta["version"] == "3.7.0"
parsed = {
    (r["word"], r["document"]): {t.idx: t for t in doc}
    for r, doc in zip(docs, nlp.pipe(r["context"] for r in docs), strict=True)
}
assert len(parsed) == len(docs) == 307 and len(obs) == 315
verbs = {r["word"] for r in saved("corpus-lexical", "focus.csv") if r["verbs"]}
records = []
for r in obs:
    w = r["word"]
    t = parsed[w, r["document"]].get(int(r["offset"]))
    ok = t is not None and t.text == w
    assert ok or not r["candidates"]
    if ok:
        assert (r["pos"], r["lemma"], r["morph"]) == (t.pos_, t.lemma_, str(t.morph))
        features = assess(t, w in verbs)
    else:
        features = dict(
            dependency="",
            head_pos="",
            relation="unknown",
            agreement="unknown",
            serial=0,
            coordinated=0,
        )
    records.append(dict(r, **features))
first = {r["host_hash"] for r in obs if r["seed"] == "20261026"}


def retain(r, rule):
    if (
        r["excluded"]
        or not r["candidates"]
        or r["part"] == "1"
        or r["supine_risk"] == "1"
        or r["prose"] == "0"
    ):
        return False
    if rule == "prose":
        return True
    if r["serial"] or r["agreement"] == "conflict":
        return False
    if rule == "screen":
        return True
    if r["coordinated"]:
        return False
    if rule == "uncoordinated":
        return True
    return r["agreement"] in ("agree", "nominal")


summary = []
pairs = {}
for scope in ["20261026", "20261223", "both", "new_hosts_only"]:
    for w in sorted({r["word"] for r in obs}):
        rows = [
            r
            for r in records
            if r["word"] == w
            and (
                scope in ("both", r["seed"])
                or (
                    scope == "new_hosts_only"
                    and r["seed"] == "20261223"
                    and r["host_hash"] not in first
                )
            )
        ]
        for rule in ["prose", "screen", "uncoordinated", "positive"]:
            selected = [r for r in rows if retain(r, rule)]
            support = defaultdict(set)
            for r in selected:
                for sense in r["candidates"].split("|"):
                    support[sense].add(r["host_hash"])
            shared = sorted(k for k, v in support.items() if len(v) >= 2)
            pairs[scope, rule, w] = bool(shared)
            summary.append(
                dict(
                    scope=scope,
                    word=w,
                    rule=rule,
                    hosts=len({r["host_hash"] for r in selected}),
                    occurrences=len(selected),
                    serial=sum(r["serial"] for r in selected),
                    coord=sum(r["coordinated"] for r in selected),
                    conflicts=sum(r["agreement"] == "conflict" for r in selected),
                    agreed=sum(r["agreement"] == "agree" for r in selected),
                    verbal_nouns=sum(r["relation"] == "verbal_noun" for r in selected),
                    shared="|".join(shared),
                )
            )
prior = saved("fineweb-five", "coverage.csv")
for r in summary:
    if r["rule"] == "prose":
        (p,) = [
            x
            for x in prior
            if x["rule"] == "prose"
            and x["word"] == r["word"]
            and x["seed"] == r["scope"]
        ]
        assert (r["hosts"], r["shared"]) == (int(p["accepted_hosts"]), p["shared_ids"])
refs = saved(
    "controls-200",
    "controls.csv",
    "7934efb88c992d33bc50cd19a9ca220d5efd7523cb273d2ed3adc379712a736a",
)
changes = saved(
    "corpus-lexical",
    "changes.csv",
    "798fb8d1c2648744392b8966507f97046db8f5b742a5dd71104f0bf8686eaa2a",
)
effects = []
for baseline in ["base", "frozen"]:
    proposed = {
        r["word"]
        for r in changes
        if r["baseline"] == baseline and r["rule"] == "clean_occurrence"
    }
    assert "descojit" not in proposed
    for cohort in ["150", "50"]:
        batch = [r for r in refs if r["cohort"] == cohort]
        assert len(batch) == int(cohort)
        for scope, rule in sorted({(s, k) for s, k, w in pairs}):
            stats = Counter()
            for r in batch:
                w = r["word"]
                b, t = int(r[baseline]), int(r["truth"])
                p = 3 if w in proposed and pairs.get((scope, rule, w), True) else b
                a, z = abs(b - t), abs(p - t)
                stats.update(
                    changed=int(b != p),
                    before=int(a >= 2),
                    after=int(z >= 2),
                    fixed=int(a >= 2 > z),
                    added=int(z >= 2 > a),
                    exact=int(z == 0),
                )
            effects.append(
                dict(baseline=baseline, cohort=cohort, scope=scope, rule=rule, **stats)
            )
out.mkdir(exist_ok=True)
save("occurrences.csv", records)
save("coverage.csv", summary)
save("effects.csv", effects)
