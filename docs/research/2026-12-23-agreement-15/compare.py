"""Check morphology only. A compatible analysis cannot establish attachment."""

import csv
import hashlib
import sys
from collections import Counter, defaultdict
from pathlib import Path

out = Path(sys.argv[1])


def read(name, pin):
    p = out / name
    if hashlib.sha256(p.read_bytes()).hexdigest() != pin:
        raise ValueError(p)
    with p.open(newline="") as f:
        return list(csv.DictReader(f))


dex = defaultdict(list)
for r in read(
    "dex.csv", "f2cad99a55a6b941f83c757ac2b7c080d60041ef58e9c7dac3dccd809f5163c2"
):
    dex[r["surface"]].append(r)


def features(surface, pos):
    types = {"ADJ": {"A"}, "NOUN": {"M", "F", "N"}, "DET": {"P"}, "PRON": {"P"}}
    return {
        ("MF"[int(r["gender"]) - 1] + "SP"[int(r["number"]) - 1])
        for r in dex[surface]
        if r["type"] in types[pos]
        and r["gender"] in ("1", "2")
        and r["number"] in ("1", "2")
    }


def reported(morph):
    fields = dict(s.split("=", 1) for s in morph.split("|"))
    return fields.get("Gender", "?")[0] + fields["Number"][0]


def join(xs):
    return "|".join(sorted(xs))


results = []
for r in read(
    "pairs.csv", "b7f947b6f3ae40ce5568fd64978ab25782efed6a6722771fb511e06879c01e3c"
):
    w, x = r["word"], r["partner"]
    left, right = features(w, r["pos"]), features(x, r["partner_pos"])
    a, b = reported(r["morph"]), reported(r["partner_morph"])
    assert left
    if not dex[x]:
        status = "missing"
    elif not right:
        assert {v["type"] for v in dex[x]} == {"V"}
        status = "verb_as_noun"
    elif left & right:
        assert a not in left or b not in right
        status = "morphology"
    elif r["partner_pos"] != "DET" and r["relation"] == "det":
        status = "pronoun_link"
    elif "Case=Dat,Gen" in r["partner_morph"] and r["relation"] == "det":
        status = "genitive_link"
    elif (
        r["relation"] == "det"
        and r["distance"] == "1"
        and "PronType=Ind" in r["partner_morph"]
    ):
        status = "article_mismatch"
    else:
        status = "attachment_unverified"
    results.append(
        dict(
            word=w,
            document=r["document"],
            partner=x,
            spacy=a,
            dex=join(left),
            partner_spacy=b,
            partner_dex=join(right),
            partner_types=join({v["type"] for v in dex[x]}),
            common=join(left & right),
            diagnostic=status,
        )
    )
print(Counter(r["diagnostic"] for r in results))
with (out / "comparison.csv").open("w", newline="") as f:
    writer = csv.DictWriter(f, results[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(results)
