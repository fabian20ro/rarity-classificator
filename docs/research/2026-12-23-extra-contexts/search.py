"""Find collateral exact matches in every retained window. Keep source text private."""

import csv
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

from extract import archive, pattern

from classificator.evaluation.dataset import _sha256, _write_csv

work, root = map(Path, sys.argv[1:])
if not __debug__:
    raise RuntimeError("Assertions required")
targets = {"muls", "ghemuit", "utilizabil", "învinețire", "descojit"}
token = re.compile(r"(?<!\w)(" + "|".join(sorted(targets)) + r")(?!\w)")


def digest(text):
    return hashlib.sha256(" ".join(text.split()).encode()).hexdigest()


pins = {}


def read(path):
    pins[str(path.relative_to(root))] = _sha256(path)
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


old = [
    r for r in read(root / "recover-200-2026-12-23/docs.csv") if r["word"] in targets
]
assert len(old) == 10
known = {r["document"] for r in old}
hosts = {r["host"] for r in old}
texts = {digest(r["context"]) for r in old}
found = []
fresh = []
seen = set()
for folder in ["fineweb-2026-10-26", "fineweb-50-2026-12-18", "fineweb-412-2026-12-22"]:
    source = root / folder / "source"
    rows = read(source / "concordances.csv")
    checkpoint = source / "checkpoint.json"
    pins[str(checkpoint.relative_to(root))] = _sha256(checkpoint)
    witnesses = json.loads(checkpoint.read_text())["state"]["witnesses"]
    assert rows == [
        {k: str(v) for k, v in r.items()}
        for key in sorted(witnesses)
        for r in witnesses[key]
    ]
    del witnesses
    print(folder, len(rows))
    for r in rows:
        text = r["context"]
        for m in token.finditer(text):
            word = m[0]
            host = urlsplit(r["url"]).hostname.removeprefix("www.")
            doc = r["sha256"]
            key = (word, doc)
            reason = (
                "old_document"
                if doc in known
                else (
                    "old_host"
                    if host in hosts
                    else "duplicate" if key in seen or digest(text) in texts else "new"
                )
            )
            found.append(
                dict(
                    word=word,
                    document=doc,
                    host_hash=digest(host),
                    anchor=r["word"],
                    source=folder,
                    offset=m.start(),
                    status=reason,
                )
            )
            if reason == "new":
                seen.add(key)
                texts.add(digest(text))
                fresh.append(dict(word=word, document=doc, host=host, context=text))
assert len(fresh) == len({r["host"] for r in fresh})
_write_csv(work / "docs.csv", list(fresh[0]), fresh)
_write_csv(work / "hits.csv", list(found[0]), found)
examples = []
parse = pattern(10)
pins["dex.sql.gz"] = _sha256(archive)
with gzip.open(archive) as stream:
    for line in stream:
        if not line.startswith(b"INSERT INTO `Meaning` VALUES "):
            continue
        buf = line.split(b" VALUES ", 1)[1].rstrip()
        i = 0
        while i < len(buf):
            row = parse.match(buf, i)
            if not row:
                raise ValueError(i)
            i = row.end()
            if row[3] != b"2":
                continue
            text = row[8][1:-1].decode().lower()
            for m in token.finditer(text):
                examples.append(
                    dict(
                        word=m[0],
                        meaning=row[1].decode(),
                        tree=row[7].decode(),
                        offset=m.start(),
                    )
                )
_write_csv(work / "examples.csv", list(examples[0]), examples)
(work / "inputs.json").write_text(json.dumps(pins, sort_keys=True, indent=2) + "\n")
