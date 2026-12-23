"""Attest the first noun of simple dictionary phrases, including definite forms."""

import gzip
import json
import re

from extract import archive, pattern, work

d = json.loads((work / "trees.json").read_text())
heads = {
    m[1].lower().encode()
    for r in d["Meaning"]
    if (m := re.match(r"^\$(\w+) (?:de )?\w+\$ =", r[7]))
}
ids = {}
for table in ["Lexeme", "InflectedForm"]:
    fmt = pattern(23 if table == "Lexeme" else 10)
    rows = []
    with gzip.open(archive) as stream:
        for line in stream:
            if not line.startswith(f"INSERT INTO `{table}` VALUES ".encode()):
                continue
            data = line.split(b" VALUES ", 1)[1].rstrip()
            i = 0
            while i < len(data):
                m = fmt.match(data, i)
                if not m:
                    raise ValueError(i)
                i = m.end()
                if table == "Lexeme":
                    if m[3][1:-1] in heads and m[15] in (b"'N'", b"'M'", b"'F'"):
                        ids[m[1]] = m[3][1:-1]
                elif m[5] in ids and int(m[6]) in (1, 5, 6, 9, 13, 14, 17, 21, 22):
                    rows.append(
                        [
                            ids[m[5]].decode(),
                            m[3][1:-1].decode(),
                            m[5].decode(),
                            m[6].decode(),
                        ]
                    )
(work / "heads.json").write_text(json.dumps(rows, ensure_ascii=False))
