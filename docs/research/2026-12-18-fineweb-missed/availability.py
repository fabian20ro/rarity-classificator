"""Count possible extra witnesses, without assuming semantic support."""

from collections import defaultdict, Counter
from decimal import Decimal
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlparse

from classificator.evaluation.dataset import _sha256

HERE = Path(__file__).resolve().parent
DOC = HERE.parent
pilot = runpy.run_path(str(DOC / "2026-12-18-nemotron-sense-100/compare.py"))
read, write = pilot["read"], pilot["write"]


def extract(source, out):
    frequencies = source / "frequencies.csv"
    snippets = source / "concordances.csv"
    hashes = {
        frequencies: json.loads((DOC / "2026-12-17-inventory-screen/sources.json").read_text())[
            "frequencies.csv"
        ],
        snippets: "4bc58a2faa75d5be50fdd801676fcc22113a023e14162da241658216dfc34eb1",
    }

    def check():
        for path, digest in hashes.items():
            if _sha256(path) != digest:
                raise ValueError(f"Changed input {path.name}")

    check()
    words = {r["word"] for r in read(pilot["AUDIT"] / "review.csv")}
    counts = defaultdict(set)
    saved = defaultdict(dict)
    for r in read(frequencies):
        if r["word"] in words:
            counts[r["word"]].add((int(r["document_count"]), int(r["host_count"])))
    for r in read(snippets):
        if r["word"] in words:
            saved[r["word"]][r["sha256"]] = urlparse(r["url"]).hostname
    rows = []
    for w in sorted(words):
        ((docs, hosts),) = counts[w]
        if len(saved[w]) != 2 or not all(saved[w].values()):
            raise ValueError("Expected two saved documents with hosts")
        rows.append(
            dict(
                word=w,
                documents=docs,
                hosts=hosts,
                saved=len(saved[w]),
                saved_hosts=len(set(saved[w].values())),
            )
        )
    check()
    write(out, rows)


def needed(docs):
    votes = Counter()
    for d in docs:
        choice = d["choice"]
        if choice.startswith("S") and json.loads(d["probabilities"], parse_float=Decimal)[
            choice
        ] >= Decimal(".90"):
            votes[choice] += 1
    return 2 - max(votes.values(), default=0)


def replay(out):
    source = HERE / "counts.csv"
    if _sha256(source) != (HERE / "counts.sha256").read_text().strip():
        raise ValueError("Changed counts")
    counts = {r["word"]: r for r in read(source)}
    with TemporaryDirectory(dir=out.parent) as tmp:
        snapshot = Path(tmp) / "predictions.csv"
        snapshot.write_bytes((pilot["HERE"] / "predictions.csv").read_bytes())
        verified = Path(tmp) / "verified"
        pilot["compare"](snapshot, verified)
        docs = defaultdict(list)
        for r in read(snapshot):
            docs[r["word"]].append(r)
        if docs.keys() != counts.keys():
            raise ValueError("Wrong inventory")
        rows = []
        for pair in read(verified / "pairs.csv"):
            w = pair["word"]
            n = needed(docs[w])
            if pair["reference"] != "same" or not n:
                continue
            c = counts[w]
            extra = int(c["documents"]) - int(c["saved"])
            hosts = int(c["hosts"]) - int(c["saved_hosts"])
            if not 0 <= hosts <= extra:
                raise ValueError("Inconsistent witness counts")
            rows.append(
                dict(
                    **c,
                    original=pair["predicted"],
                    needed=n,
                    extra_docs=extra,
                    extra_hosts=hosts,
                    enough_docs=int(extra >= n),
                    enough_new_hosts=int(hosts >= n),
                )
            )
        if len(rows) != 11:
            raise ValueError("Expected 11 missed audit positives")
        write(out, rows)


if __name__ == "__main__":
    (extract if len(sys.argv) == 3 else replay)(*map(Path, sys.argv[1:]))
