"""Read only selected records from the pinned public dexonline dump. Never execute SQL."""

import csv
import gzip
import json
import re
import sys
from pathlib import Path

from classificator.evaluation.dataset import _sha256

here = Path(__file__).resolve().parent
pool = here.parent / "2026-12-22-context-1800/results/forms.csv"
work = Path(sys.argv[1])
controls = len(sys.argv) > 2 and sys.argv[2] == "--controls"
if controls:
    pool = work / "controls.csv"
    if (
        _sha256(pool)
        != "b06bc47ae9c6d54054b86a8c94a6a185a49f0b175b5dbbc1798cf8f5c2fa1481"
    ):
        raise ValueError(pool)
archive = work / "dex.sql.gz"
if (
    _sha256(archive)
    != "d819bd45e972b90d35d09b0295fb770e765335d5d38d137e869928e17b5276ce"
):
    raise ValueError("Different dexonline release")
with pool.open() as f:
    words = {
        r["word"]
        for r in csv.DictReader(f)
        if controls or r["conservative_pool"] == "1"
    }
# Only parse the INSERT syntax for these two tables. Fail on any unmatched input.
field = rb"(?:'(?:[^'\\]++|\\.)*+'|NULL|-?[0-9]+(?:\.[0-9]+)?)"


def pattern(n):
    return re.compile(rb"\(" + b",".join([b"(" + field + b")"] * n) + rb"\)(?:,|;$)")


def rows(table, n):
    prefix = f"INSERT INTO `{table}` VALUES ".encode()
    parse = pattern(n)
    with gzip.open(archive) as stream:
        for line in stream:
            if not line.startswith(prefix):
                continue
            data = line[len(prefix) :].rstrip()
            i = 0
            while i < len(data):
                m = parse.match(data, i)
                if not m:
                    raise ValueError((table, i))
                i = m.end()
                yield m


formats = {b"Source": pattern(29), b"Definition": pattern(14)}


def extract():
    records = []
    with gzip.open(archive) as stream:
        for line in stream:
            if not line.startswith(
                (b"INSERT INTO `Definition` ", b"INSERT INTO `Source` ")
            ):
                continue
            table = line.split(b"`", 2)[1]
            data = line.split(b" VALUES ", 1)[1].rstrip()
            offset = 0
            while offset < len(data):
                match = formats[table].match(data, offset)
                if not match:
                    raise ValueError((table, offset, data[offset : offset + 60]))
                offset = match.end()
                if table == b"Definition" and match[4][1:-1].decode() not in words:
                    continue

                def decode(x):
                    if not x.startswith(b"'"):
                        return x.decode()
                    return re.sub(r"\\(['\\])", r"\1", x[1:-1].decode())

                records.append([table.decode(), *map(decode, match.groups())])
    (work / "records.json").write_text(json.dumps(records, ensure_ascii=False))


if __name__ == "__main__":
    extract()
