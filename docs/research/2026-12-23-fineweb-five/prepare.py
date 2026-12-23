"""Combine completed, verified excerpts. Exclude prior documents and hosts across controls."""

import csv
import hashlib
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

from classificator.evaluation.dataset import _sha256, _write_csv

if not __debug__:
    raise RuntimeError("Assertions required")
work = Path(sys.argv[1])
prior = Path(__file__).resolve().parents[1] / "2026-12-23-extra-contexts/results"


def rows(p):
    with p.open(newline="") as f:
        return list(csv.DictReader(f))


def digest(text):
    return hashlib.sha256(" ".join(text.split()).encode()).hexdigest()


old = rows(prior / "hits.csv")
known = {r["document"] for r in old}
hosts = {r["host_hash"] for r in old}
assert len(known) == 15
docs = []
log = []
seen = set()
texts = set()
groups = set()
for seed in [20261026, 20261223]:
    d = work / str(seed)
    if not (d / "manifest.json").exists():
        break
    m = json.loads((d / "manifest.json").read_text())
    assert m["protocol"]["seed"] == seed
    for name, pin in m["artifacts"].items():
        assert _sha256(d / name) == pin
    ledger = json.loads((d / "budget.json").read_text())
    charge = ledger["binding"]["initial_bytes"] + sum(
        r["reserved"] if r["status"] == "pending" else r["received"] + 8192
        for r in ledger["requests"]
    )
    assert (
        charge == ledger["charged_bytes"] == m["budget"]["charged_bytes"] <= 480 << 20
    )
    assert (
        sum(r.get("received", 0) for r in ledger["requests"])
        == ledger["received_bytes"]
    )
    plan = {(r["shard"], r["row_group"]) for r in rows(d / "sampling.csv")}
    log.append(
        dict(
            seed=seed,
            documents=m["counts"]["examined_documents"],
            primary=m["counts"]["primary_documents"],
            overlap_groups=len(groups & plan),
            charged=charge,
            received=ledger["received_bytes"],
            stop=m["stop_reason"],
            sampling=m["artifacts"]["sampling.csv"],
            concordances=m["artifacts"]["concordances.csv"],
        )
    )
    groups.update(plan)
    frequencies = {
        r["word"]: int(r["document_count"]) for r in rows(d / "frequencies.csv")
    }
    hits = rows(d / "concordances.csv")
    for w, n in frequencies.items():
        assert sum(r["word"] == w for r in hits) == n
    if seed == 20261026:
        assert frequencies == dict(
            ghemuit=68, muls=64, utilizabil=41, învinețire=3, descojit=2
        )
        assert known <= {r["sha256"] for r in hits}
    for r in hits:
        w, doc = r["word"], r["sha256"]
        host = urlsplit(r["url"]).hostname.removeprefix("www.")
        text = r["context"]
        key = (w, doc)
        reason = (
            "prior_document"
            if doc in known
            else (
                "prior_host"
                if digest(host) in hosts
                else "duplicate" if key in seen or (w, digest(text)) in texts else ""
            )
        )
        if key in seen:
            continue
        docs.append(
            dict(
                word=w,
                document=doc,
                host=digest(host),
                context=text,
                seed=seed,
                reason=reason,
            )
        )
        seen.add(key)
        texts.add((w, digest(text)))
_write_csv(work / "docs.csv", list(docs[0]), docs)
_write_csv(work / "transfer.csv", list(log[0]), log)
print(log)
