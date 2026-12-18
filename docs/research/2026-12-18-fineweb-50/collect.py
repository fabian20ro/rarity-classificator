"""One private bounded replay of the frozen FineWeb sample."""

import csv
import json
from pathlib import Path
import sys
from classificator.evaluation.dataset import _sha256, _write_csv
from classificator.evaluation.fineweb import export_fineweb_frequencies, REVISION

DOC = Path(__file__).resolve().parents[1]
SAMPLING = "4348e995a784423322f36126df44fbe3dbfc1cfd2cf6f3c2c0c93e6bb1a5eb55"


def targets(archive):
    path = archive / "nemotron-strict-2026-12-18/simulation/large.csv"
    if (
        _sha256(path)
        != json.loads((DOC / "2026-12-18-nemotron-simulation/report.json").read_text())["large.csv"]
    ):
        raise ValueError("Changed population")
    with path.open(newline="") as stream:
        result = {
            r["word"]: r
            for r in csv.DictReader(stream)
            if r["baseline"] == "4" and r["defined"] == "1"
        }
    if len(result) != 50:
        raise ValueError("Wrong population")
    return result


def collect(archive, work):
    shards = archive / "fineweb-2026-10-26/inputs/shards.json"
    if (
        _sha256(shards) != "95aa3b5aed6843d726fadd16dc15e7b0266405481b96f59fa77ba6e4f270bc4e"
        or REVISION != "af9c13333eb981300149d5ca60a8e9d659b276b9"
    ):
        raise ValueError("Changed FineWeb revision")
    vocab = work / "forms.csv"
    rows = [dict(word_id=r["word_id"], word=w, type=r["pos"]) for w, r in targets(archive).items()]
    _write_csv(vocab, list(rows[0]), rows)
    result = export_fineweb_frequencies(vocab, shards, work / "source", witness_limit=164)
    if result["artifacts"]["sampling.csv"] != SAMPLING:
        raise ValueError("Incomplete or changed sample")
    print(result["counts"]["examined_documents"], result["budget"]["received_bytes"])


if __name__ == "__main__":
    collect(*map(Path, sys.argv[1:]))
