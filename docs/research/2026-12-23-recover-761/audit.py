"""Rejoin pinned lexicon paths to the exact archived occurrence offsets."""

import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from classificator.evaluation.dataset import _sha256

controls = sys.argv[4:] == ["--controls"]
work, old, out = map(Path, sys.argv[1:4])
pool = Path(__file__).resolve().parents[1] / "2026-12-22-context-1800/results/forms.csv"
pins = [
    (
        work / "heads.json",
        "ef31a44dc05a09e711435b1614312d9e76eadff01d23ce916be3bdc84a87a2e8",
    ),
    (pool, "bfeca15bda1be53dfa2be334c8741218c628416063559d6bd258d7104acd9ef4"),
    (
        work / "trees.json",
        "3099aa62f74fc8368e43312c72af6b024be01ca6638b957775b3ad9161d06bcb",
    ),
    (
        work / "records.json",
        "81d6bd0d6514f6082f2fe40bcc070c81d763837bbb608f0016dbe6838a0297dd",
    ),
    (
        old / "docs.csv",
        "a3d62c5a188dcc64645ff74cfaac4aff0d2d87afa8ba727b4ce5c5cc275fd312",
    ),
    (
        old / "occurrences.csv",
        "6128e7f2feedd072635d0ecb78b1e074a8e50c4bf7597de68d7a33e36bfca8df",
    ),
]
if controls:
    pool = work / "controls.csv"
    pins = [
        (work / name, sha)
        for name, sha in {
            "controls.csv": "b06bc47ae9c6d54054b86a8c94a6a185a49f0b175b5dbbc1798cf8f5c2fa1481",
            "heads.json": "fd79296ee0659b9d5698d745c3b7889fccb662a2090c3a6721d570a0472a2587",
            "records.json": "8ffaee11abe2aaab849614b19c1b165ee7304414e4a15466975c078e794c21bb",
            "trees.json": "c20ee58598802f4cdd9777add5d5caa66370c1d7994582e1b826d8351e663b1e",
            "docs.csv": "97775fed38687f4ab6f6aee3e6884f2697175ca9d99d79974456211dc98d837c",
            "occurrences.csv": "725fcfccc7bc52197ec616c17f8ccb1c00732ccf752c010a7117292bb26f05e6",
        }.items()
    ]
    if work != old:
        raise ValueError(old)
for p, sha in pins:
    if _sha256(p) != sha:
        raise ValueError(p)


def read(p):
    with p.open(newline="") as f:
        yield from csv.DictReader(f)


def save(p, rows):
    with p.open("w", newline="") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def join(xs):
    return "|".join(sorted(set(xs)))


def group(rows, i):
    g = defaultdict(list)
    for r in rows:
        g[r[i]].append(r)
    return g


d = json.loads((work / "trees.json").read_text())
src = {
    r[1]: r[2]
    for r in json.loads((work / "records.json").read_text())
    if r[0] == "Source"
}
tags = {r[0]: r[2] for r in d["Tag"]}
labels = defaultdict(set)
for _, i, typ, k, *_ in d["ObjectTag"]:
    labels[typ, i].add(tags[k])


def index(k):
    return {r[0]: r for r in d[k]}


entry, tree, meaning = map(index, ["Entry", "Tree", "Meaning"])
lex = group(d["Lexeme"], 2)
el = group(d["EntryLexeme"], 2)
te = group(d["TreeEntry"], 2)
ms = group(d["MeaningSource"], 1)
tm = group(d["Meaning"], 6)
docs = {(r["word"], r["document"]): r["context"] for r in read(old / "docs.csv")}
occ = group(read(old / "occurrences.csv"), "word")
pos = {
    "A": "adjectiv",
    "F": "substantiv feminin",
    "M": "substantiv masculin",
    "N": "substantiv neutru",
    "V": "verb",
    "VT": "verb",
}


def chain(m):
    path = []
    while m:
        if m in path or (path and m[6] != path[0][6]):
            raise ValueError(m[0])
        path.append(m)
        m = meaning[m[1]] if m[1] != "0" else None
    return path[::-1]


def models(r):
    allowed = set(r["detail"].split("|"))
    if "MF" in allowed:
        allowed.update(["M", "F"])
    return allowed


def eligible(r, l, e, main, t, path, tags):
    model = l[14]
    if (
        main != "1"
        or model not in models(r)
        or model not in pos
        or pos.get(model) not in labels["2", l[0]]
    ):
        return "lemma_pos"
    if e[2] != "4" or t[3] != "0":
        return "unfinished"
    if any(
        r["word"] not in re.split(r" / ", x[1].split(" (")[0].split(",")[0])
        for x in [e, t]
    ):
        return "heading"
    if any(x[2] not in ("0", "5") for x in path):
        return "parent"
    m = path[-1]
    if not ms[m[0]]:
        return "source"
    if not re.search(r"\w", m[7]) or m[7].endswith((":", "=")):
        return "empty_or_scope"
    if (
        any(x[2] == "5" or "=" in x[7] or x[7].startswith("$") for x in path)
        or "(în) sintagmă" in tags
    ):
        return "phrase"
    if model == "VT":
        for x in path:
            scope = labels["3", x[0]]
            if "intranzitiv" in scope and "tranzitiv" not in scope:
                return "transitivity"
    if l[16] not in ("", "V", "S", "U"):
        return "restriction"
    return "candidate"


def matches(o, l, tags):
    expected = {"V": "VERB", "VT": "VERB", "A": "ADJ"}.get(l[14], "NOUN")
    if o["direct"] != "True" or o["pos"] != expected:
        return False
    morph = set(o["morph"].split("|"))
    if l[16] == "U" and "VerbForm=Fin" in morph and "Person=3" not in morph:
        return False
    if (
        "(numai) singular" in tags or "(la) singular" in tags or l[16] == "S"
    ) and "Number=Sing" not in morph:
        return False
    if "(la) plural" in tags and "Number=Plur" not in morph:
        return False
    if "articulat" in tags and "Definite=Def" not in morph:
        return False
    if "feminin" in tags and "Gender=Fem" not in morph:
        return False
    if "neutru" in tags and l[14] != "N":
        return False
    if l[14] in ("N", "M", "F"):
        gender = (
            "Fem"
            if l[14] == "F" or (l[14] == "N" and "Number=Plur" in morph)
            else "Masc"
        )
        if "Gender=" + gender not in morph:
            return False
    return True


heads = group(json.loads((work / "heads.json").read_text()), 0)


def phrase_hits(m, w, rs, l, tags):
    # Only a noun + target or noun + de + target, anchored to this exact occurrence.
    match = re.match(r"^\$(\w+) (de )?" + re.escape(w) + r"\$ = .+", m[7], re.I)
    found = set()
    if match:
        for _, form, lex_id, infl in heads[match[1].lower()]:
            before = (
                r"(?<!\w)"
                + re.escape(form)
                + r"\s+"
                + (r"de\s+" if match[2] else "")
                + r"\Z"
            )
            for o in rs:
                if matches(o, l, tags) and re.search(
                    before, docs[w, o["document"]][: int(o["offset"])]
                ):
                    found.add(o["document"])
    return found


literals = group(
    [
        r
        for r in json.loads((work / "records.json").read_text())
        if r[0] == "Definition" and r[3] in ("1", "2") and r[6] == "0"
    ],
    4,
)
forms = []
paths = []
private = []
for r in read(pool):
    if not controls and r["conservative_pool"] != "1":
        continue
    w = r["word"]
    rs = occ[w]
    pair = (
        len({o["host"] for o in rs}) == 2
        and len({o["document"] for o in rs}) == 2
        and len({" ".join(docs[w, o["document"]].split()) for o in rs}) == 2
    )
    if not controls and not pair:
        raise ValueError(w)
    for o in rs:
        a = int(o["offset"])
        if docs[w, o["document"]][a : a + len(w)] != w or (
            not controls and (o["direct"] != "True" or o["pos"] != r["same_pos"])
        ):
            raise ValueError(w)
    candidates = set()
    shared = set()
    phrases = set()
    reasons = Counter()
    for l in lex[w]:
        for link in el[l[0]]:
            e = entry[link[1]]
            for rel in te[e[0]]:
                t = tree[rel[1]]
                for m in tm[t[0]]:
                    if m[2] not in ("0", "5"):
                        continue
                    path = chain(m)
                    tags = labels["2", l[0]] | labels["6", e[0]] | labels["7", t[0]]
                    for x in path:
                        tags.update(labels["3", x[0]])
                    status = eligible(r, l, e, link[5], t, path, tags)
                    hits = set()
                    if status == "candidate":
                        candidates.add(m[0])
                        hits = {o["document"] for o in rs if matches(o, l, tags)}
                        if pair and len(hits) == 2:
                            shared.add(m[0])
                    if status == "phrase" and not any(x[2] == "5" for x in path[:-1]):
                        hits = phrase_hits(m, w, rs, l, tags)
                        if pair and len(hits) == 2:
                            phrases.add(m[0])
                    reasons[status] += 1
                    source_ids = join(x[2] for x in ms[m[0]])
                    row = dict(
                        word=w,
                        kind="Meaning",
                        loc=r["detail"],
                        lexeme=l[0],
                        model=l[14],
                        restriction=l[16],
                        entry=e[0],
                        tree=t[0],
                        sense=m[0],
                        ancestors="/".join(x[0] for x in path[:-1]),
                        tags=join(tags),
                        source_ids=source_ids,
                        sources=join(src[x[2]] for x in ms[m[0]]),
                        sha256=hashlib.sha256(m[7].encode()).hexdigest(),
                        status=status,
                        documents=join(hits),
                    )
                    paths.append(row)
                    private.append(
                        dict(
                            row,
                            text=m[7],
                            context=json.dumps(
                                [x[7] for x in path[:-1]], ensure_ascii=False
                            ),
                        )
                    )
    if not candidates:
        # Single-sense DEX articles only. Preserve qualifiers and reject references.
        for article in literals[w]:
            text = article[5]
            header = re.match(
                r"^@([^,@]+)[^@]*@(?: \$[^$]+\$)? #(s\. f\.|s\. n\.|adj\.)# (.+?) - ",
                text,
            )
            if not header or header[1].lower().replace("'", "") != w:
                continue
            model = {"s. f.": "F", "s. n.": "N", "adj.": "A"}[header[2]]
            if model not in models(r) or "@" in header[3] or "$" in header[3]:
                continue
            if set(re.findall("#(.*?)#", header[3])) - {"Livr.", "Chim."}:
                continue
            for l in lex[w]:
                if (
                    l[14] != model
                    or pos[model] not in labels["2", l[0]]
                    or l[16] not in ("", "S")
                ):
                    continue
                tags = labels["2", l[0]] | set(re.findall("#(.*?)#", header[3]))
                hits = {o["document"] for o in rs if matches(o, l, tags)}
                sid = "D" + article[1]
                candidates.add(sid)
                if pair and len(hits) == 2:
                    shared.add(sid)
                reasons["literal"] += 1
                row = dict(
                    word=w,
                    kind="Definition",
                    loc=r["detail"],
                    lexeme=l[0],
                    model=model,
                    restriction=l[16],
                    entry="",
                    tree="",
                    sense=sid,
                    ancestors="",
                    tags=join(tags),
                    source_ids=article[3],
                    sources=src[article[3]],
                    sha256=hashlib.sha256(text.encode()).hexdigest(),
                    status="literal",
                    documents=join(hits),
                )
                paths.append(row)
                private.append(dict(row, text=text, context="[]"))
    forms.append(
        dict(
            word=w,
            phrase_ids=join(phrases),
            pos=r["loc"],
            detail=r["detail"],
            models=join(l[14] for l in lex[w]),
            occurrences=len(rs),
            documents=join(o["document"] for o in rs),
            candidates=len(candidates),
            shared=len(shared),
            common_ids=join(shared),
            diagnostic=json.dumps(reasons, sort_keys=True),
        )
    )
if len(forms) != (200 if controls else 761):
    raise ValueError("incomplete")
out.mkdir(exist_ok=True)
save(work / "definitions.csv", private)
save(out / "paths.csv", paths)
save(out / "forms.csv", forms)
for key in ["A", "N", "V", "all"]:
    rows = [r for r in forms if key in (r["pos"], "all")]
    print(
        key,
        len(rows),
        sum(bool(r["candidates"]) for r in rows),
        sum(bool(r["shared"]) for r in rows),
        sum(r["shared"] == 1 for r in rows),
        sum(r["shared"] for r in rows),
    )
print(
    len(paths),
    Counter(p["status"] for p in paths),
    sum(r["occurrences"] for r in forms),
)
print([r["word"] for r in forms if not r["candidates"]])
