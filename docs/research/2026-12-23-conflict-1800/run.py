"""Offline paired comparison at fixed document, lexical path and offset."""

import csv
import hashlib
import sys
from collections import defaultdict
from pathlib import Path

import spacy
from grammar import prose_ok, risks
from lexical_match import matches
from syntax import assess

from classificator.evaluation.definition_frequency import TOKEN

if not __debug__:
    raise RuntimeError("Assertions required")
work, out = map(Path, sys.argv[1:])
root = Path(__file__).resolve().parents[1]


def read(path, pin):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == pin, path
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def save(name, rows):
    with (out / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def split(s):
    return set(s.split("|")) - {""}


def join(s):
    return "|".join(sorted(s))


forms = {
    r["word"]: r
    for r in read(
        root / "2026-12-22-context-1800/results/forms.csv",
        "bfeca15bda1be53dfa2be334c8741218c628416063559d6bd258d7104acd9ef4",
    )
}
lex = root / "2026-12-23-recover-761/results"
extra = {
    r["word"]: r
    for r in read(
        lex / "forms.csv",
        "745963b89f9796b2242703205b990f6d2a61db7d7ea9e216efe446c3c65dddd8",
    )
}
paths = defaultdict(list)
for i, p in enumerate(
    read(
        lex / "paths.csv",
        "c8eed743ce8ba34b36bf588e2be5c2bfd88e0c20c9dc50e44503c4f36fc4d5b2",
    ),
    2,
):
    if len(split(p["documents"])) == 2:
        assert p["status"] in {"candidate", "literal", "phrase"}
        paths[p["word"]].append((i, p))
verbs = {
    r["word"]
    for r in read(
        out / "participles.csv",
        "8bf4a5355a221488b192c59e23a6d3f005b3c629d81ac45e176891fc7c0b4405",
    )
}
docs = read(
    work / "docs.csv",
    "a3d62c5a188dcc64645ff74cfaac4aff0d2d87afa8ba727b4ce5c5cc275fd312",
)
obs = read(
    work / "occurrences.csv",
    "6128e7f2feedd072635d0ecb78b1e074a8e50c4bf7597de68d7a33e36bfca8df",
)
nlp = spacy.load("ro_core_news_sm", exclude=["ner"])
assert nlp.meta["version"] == "3.7.0"
parsed = {
    (r["word"], r["document"]): doc
    for r, doc in zip(docs, nlp.pipe(r["context"] for r in docs), strict=True)
}
assert len(parsed) == len(docs) == 3600 and len(forms) == 1800 and len(extra) == 761
assert len({(o["word"], o["document"], o["offset"]) for o in obs}) == len(obs) == 3679
items = defaultdict(list)
for o in obs:
    w, h, a = o["word"], o["document"], int(o["offset"])
    doc = parsed[w, h]
    assert doc.text[a : a + len(w)] == w
    t = next((x for x in doc if x.idx == a and x.text == w), None)
    if t is None:
        assert not o["pos"] and o["direct"] == "False"
        status = "unaligned"
    else:
        assert (t.pos_, t.lemma_, str(t.morph)) == (o["pos"], o["lemma"], o["morph"])
        status = assess(t, w in verbs)["agreement"]
    ids = split(o["options"])
    for i, p in paths[w]:
        assert h in split(p["documents"])
        if p["status"] == "phrase":
            assert extra[w]["occurrences"] == "2"
        if matches(o, p["model"], p["restriction"], split(p["tags"])):
            ids.add(
                ("phrase" if p["status"] == "phrase" else "dex") + f":{i}:" + p["sense"]
            )
    assert not ids or o["direct"] == "True"
    part, sup = risks(doc.text[:a], o["morph"], w in verbs)
    exact = any(m.start() == a and m.group() == w for m in TOKEN.finditer(doc.text))
    items[w].append(
        dict(
            word=w,
            document=h,
            offset=a,
            pos=o["pos"],
            agreement=status,
            conflict=int(status == "conflict"),
            part=int(part),
            supine=int(sup),
            prose=int(exact and not part and not sup and prose_ok(doc.text, a, w)),
            paths=join(ids),
        )
    )
assert items.keys() == forms.keys()


def shared(rows, prose, filter_conflict):
    by_doc = defaultdict(set)
    for r in rows:
        ids = by_doc[r["document"]]
        if (not prose or r["prose"]) and (not filter_conflict or not r["conflict"]):
            ids.update(split(r["paths"]))
    assert len(by_doc) == 2
    return set.intersection(*by_doc.values())


results = []
for w, f in forms.items():
    rs = items[w]
    pair = f["distinct_hosts"] == "2" and f["duplicate_snippet"] == "0"
    rec = dict(
        word=w,
        pos=f["loc"] if "|" not in f["loc"] else "multiple",
        dictionary_part=int(w in verbs),
        observed_part=int(f["any_part"]),
        conflict=int(any(r["conflict"] for r in rs)),
    )
    for mode in ["lexical", "prose"]:
        before, after = [
            shared(rs, mode == "prose", flag) if pair else set()
            for flag in (False, True)
        ]
        assert after <= before
        if mode == "lexical":
            assert len(
                {k for k in before if not k.startswith(("dex:", "phrase:"))}
            ) == int(f["shared_candidates"])
            for prefix, col in [("dex:", "common_ids"), ("phrase:", "phrase_ids")]:
                assert {
                    k.split(":")[-1] for k in before if k.startswith(prefix)
                } == split(extra.get(w, {}).get(col, ""))
        for label, ids in [("before", before), ("after", after)]:
            rec[mode + "_" + label] = int(bool(ids))
            rec[mode + "_" + label + "_ids"] = join(ids)
            rec[mode + "_standalone_" + label] = int(
                any(not k.startswith("phrase:") for k in ids)
            )
        rec[mode + "_lost"] = int(bool(before) and not after)
    results.append(rec)
summary = []
for group in [
    (),
    ("pos",),
    ("dictionary_part",),
    ("observed_part",),
    ("pos", "dictionary_part"),
    ("pos", "observed_part"),
]:
    batches = defaultdict(list)
    for r in results:
        batches[tuple(r[k] for k in group)].append(r)
    for key, rs in sorted(batches.items()):
        row = dict(pos="all", dictionary_part="all", observed_part="all", forms=len(rs))
        row.update(zip(group, key))
        row.update(
            {
                k: sum(r[k] for r in rs)
                for k, v in rs[0].items()
                if isinstance(v, int) and k not in ("dictionary_part", "observed_part")
            }
        )
        summary.append(row)
assert (
    summary[0]["lexical_before"] == 755
    and summary[0]["lexical_standalone_before"] == 752
)
save("forms.csv", results)
save("occurrences.csv", [r for rs in items.values() for r in rs])
save("summary.csv", summary)
