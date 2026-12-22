"""Restrict the public structured lexicon to exact main lemmas, without SQL."""

import gzip
import json
from collections import defaultdict

from extract import archive, pattern, words, work

data = defaultdict(list)


def read(spec):
    formats = {k.encode(): pattern(n) for k, n in spec.items()}
    with gzip.open(archive) as stream:
        for line in stream:
            if not line.startswith(b"INSERT INTO "):
                continue
            table = line.split(b"`", 2)[1]
            if table not in formats:
                continue
            buf = line.split(b" VALUES ", 1)[1].rstrip()
            i = 0
            while i < len(buf):
                m = formats[table].match(buf, i)
                if not m:
                    raise ValueError((table, buf[i : i + 80]))
                i = m.end()
                yield table, m


def add(t, m):
    data[t.decode()].append(
        [x.decode().strip("'").replace("\\'", "'") for x in m.groups()]
    )


for t, m in read(dict(Lexeme=23)):
    if m[3][1:-1].decode() in words:
        add(t, m)
lex = {r[0].encode() for r in data["Lexeme"]}
entries = set()
trees = set()
for t, m in read(dict(EntryLexeme=8, TreeEntry=7)):
    if t == b"EntryLexeme" and m[3] in lex:
        add(t, m)
        entries.add(m[2])
    if t == b"TreeEntry" and m[3] in entries:
        add(t, m)
        trees.add(m[2])
ids = set()
for t, m in read(
    dict(Entry=9, Meaning=10, MeaningSource=7, ObjectTag=6, Tag=11, Tree=6)
):
    if t == b"Meaning" and m[7] in trees:
        ids.add(m[1])
    if (
        t == b"Entry"
        and m[1] in entries
        or t == b"Tree"
        and m[1] in trees
        or t == b"Tag"
        or t == b"Meaning"
        and m[1] in ids
        or t == b"MeaningSource"
        and m[2] in ids
        or t == b"ObjectTag"
        and m[2] in {b"2": lex, b"3": ids, b"6": entries, b"7": trees}.get(m[3], ())
    ):
        add(t, m)
print({k: len(v) for k, v in data.items()})
(work / "trees.json").write_text(json.dumps(data, ensure_ascii=False))
