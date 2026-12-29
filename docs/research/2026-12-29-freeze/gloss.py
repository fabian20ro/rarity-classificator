"""Read selected structured fields only, never execute dump SQL."""

import hashlib, gzip, csv, re, json
from pathlib import Path

archive = Path("../d1/recover-761-2026-12-23/dex.sql.gz")
out = Path("build/variants-loc6")


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


if sha(archive) != "d819bd45e972b90d35d09b0295fb770e765335d5d38d137e869928e17b5276ce":
    raise ValueError("dexonline release")
field = rb"(?:'(?:[^'\\]++|\\.)*+'|NULL|-?[0-9]+(?:\.[0-9]+)?)"


def pattern(n):
    return re.compile(rb"\(" + b",".join([b"(" + field + b")"] * n) + rb"\)(?:,|;$)")


rx = pattern(10)


def clean(x):
    return re.sub(r"\\(['\\])", r"\1", x[1:-1].decode()) if x.startswith(b"'") else x.decode()


with gzip.open(archive) as stream, Path("build/loc6-frozen-v1/gloss.csv").open("w") as f:
    wr = csv.writer(f)
    for line in stream:
        if not line.startswith(b"INSERT INTO `Meaning`"):
            continue
        for m in rx.finditer(line.split(b" VALUES ", 1)[1]):
            if m[2] == m[3] == b"0":
                wr.writerow([m[1].decode(), clean(m[8])])
