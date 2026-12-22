"""Two independent ledgers capped at 480 MiB each including request reserves."""

import csv
import sys
from pathlib import Path

from classificator.evaluation.dataset import _sha256, _write_csv
from classificator.evaluation.fineweb import export_fineweb_frequencies

root, work = map(Path, sys.argv[1:])
old = root / "fineweb-2026-10-26"
shards = old / "inputs/shards.json"
vocab = old / "source/vocabulary.csv"
if not __debug__:
    raise RuntimeError("Assertions required")
assert (
    _sha256(shards)
    == "95aa3b5aed6843d726fadd16dc15e7b0266405481b96f59fa77ba6e4f270bc4e"
)
assert (
    _sha256(vocab) == "3bace080fd7d8297effa6e7d8941ba7bb71be1bcaaa2c519dabad9e91b09780b"
)
words = {"ghemuit", "muls", "utilizabil", "învinețire", "descojit"}
with vocab.open() as f:
    rows = [r for r in csv.DictReader(f) if r["word"] in words]
assert len(rows) == 8 and {r["word"] for r in rows} == words
v = work / "forms.csv"
if not v.exists():
    _write_csv(v, list(rows[0]), rows)
with v.open() as f:
    assert list(csv.DictReader(f)) == rows
for seed in [20261026, 20261223]:
    folder = work / str(seed)
    result = export_fineweb_frequencies(
        v, shards, folder, seed=seed, witness_limit=200, max_bytes=480 << 20
    )
    print(seed, result["counts"], result["budget"]["charged_bytes"], flush=True)
    if seed == 20261026 and result["stop_reason"] == "document_limit":
        assert (
            result["artifacts"]["sampling.csv"]
            == "4348e995a784423322f36126df44fbe3dbfc1cfd2cf6f3c2c0c93e6bb1a5eb55"
        )
