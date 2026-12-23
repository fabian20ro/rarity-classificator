"""Replay the archived conflicts at exact offsets."""

import csv
import hashlib
import sys
from pathlib import Path

import spacy
from syntax import agreement, assess

work, out = map(Path, sys.argv[1:])
prior = Path(__file__).resolve().parents[1] / "2026-12-23-conflict-1800/results"


def read(p, pin):
    if hashlib.sha256(p.read_bytes()).hexdigest() != pin:
        raise ValueError(p)
    with p.open(newline="") as f:
        return list(csv.DictReader(f))


lost = {
    r["word"]: r["prose_lost"]
    for r in read(
        prior / "forms.csv",
        "402ff8b4264b0d58e0155bcf27f2e3d48470271e21084f53fb229c4f82a35f4a",
    )
    if r["lexical_lost"] == "1"
}
docs = {
    (r["word"], r["document"]): r["context"]
    for r in read(
        work / "docs.csv",
        "a3d62c5a188dcc64645ff74cfaac4aff0d2d87afa8ba727b4ce5c5cc275fd312",
    )
}
nlp = spacy.load("ro_core_news_sm", exclude=["ner"])
assert nlp.meta["version"] == "3.7.0"
pairs = []
for r in read(
    prior / "occurrences.csv",
    "9553183588d455c2b8c0736a5e1559a8571011768d74d8e556b47383cd7ac6c5",
):
    w, h = r["word"], r["document"]
    if w not in lost or not r["paths"] or r["conflict"] != "1":
        continue
    doc = nlp(docs[w, h])
    t = next(t for t in doc if t.idx == int(r["offset"]) and t.text == w)
    assert assess(t, False)["agreement"] == "conflict"
    if t.pos_ == "ADJ":
        assert t.dep_ == "amod"
        x = t.head
    else:
        (x,) = [
            x for x in t.children if x.dep_ == "det" and agreement(t, x) == "conflict"
        ]
    pairs.append(
        dict(
            word=w,
            document=h,
            offset=t.idx,
            prose_lost=lost[w],
            partner=x.text,
            partner_offset=x.idx,
            distance=abs(t.i - x.i),
            relation="amod" if t.pos_ == "ADJ" else "det",
            pos=t.pos_,
            lemma=t.lemma_,
            morph=str(t.morph),
            partner_pos=x.pos_,
            partner_lemma=x.lemma_,
            partner_morph=str(x.morph),
        )
    )
assert len(pairs) == 18 and {r["word"] for r in pairs} == set(lost)
with (out / "pairs.csv").open("w", newline="") as f:
    writer = csv.DictWriter(f, pairs[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(pairs)
