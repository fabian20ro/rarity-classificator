"""Read participles for the full pinned control list from the private archive."""

import csv
import gzip

from extract import archive, controls, pattern, words, work

if not controls:
    raise ValueError("use --controls")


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


keys = {w.encode() for w in words}
ids = [
    (m[3][1:-1].decode(), m[5].decode(), m[6].decode())
    for m in rows("InflectedForm", 10)
    if m[6] in (b"52", b"106") and m[3][1:-1] in keys
]
wanted = {k.encode() for _, k, _ in ids}
lemmas = {
    m[1].decode(): m[3][1:-1].decode()
    for m in rows("Lexeme", 23)
    if m[1] in wanted and m[15] in (b"'VT'", b"'V'")
}
with (work / "participles.csv").open("w", newline="") as f:
    writer = csv.writer(f, lineterminator="\n")
    writer.writerow(["word", "lexeme", "inflection", "verb"])
    for w, k, i in sorted(set(ids)):
        writer.writerow([w, k, i, lemmas[k]])
