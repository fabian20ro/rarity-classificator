"""Regenerate alternative counts locally or replay the compact frozen CSV."""

import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.ambiguity import screen, spelling_counts
from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.dataset import _sha256, _read_csv

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCORES = ROOT / "2026-12-15-d1-gap/results/dec.csv"
POS = ROOT / "2026-11-09-spacy-pos/comparison.csv"
PAIRS = ROOT / "2026-11-14-document-confirmation/comparison.csv"
ALT = HERE / "alternatives.csv"
HASHES = {
    SCORES: "ba9e72e3a4c0c9b8315cbca1ef40f19745f0696c13489fc01fd44573a754e2c5",
    POS: "6a6dae9c9f1e281ae5431507e615f54b6ebb221a9c98bc7264cbf273552c34be",
    PAIRS: "eadc18a5174670231c76c8529e0a1f814e9c8213a08e09a5b40651389fb72c85",
    ALT: "cf18fc3d30bff4a238bf5641abaf2e67093b55ae3eea00c6bb51113a35dc5cb3",
}


def write(path, rows):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def extract(vocabulary, output):
    from wordfreq import get_frequency_dict

    if _sha256(vocabulary) != "3bace080fd7d8297effa6e7d8941ba7bb71be1bcaaa2c519dabad9e91b09780b":
        raise ValueError("Changed vocabulary")
    words = _read_csv(vocabulary, {"word"})
    counts = spelling_counts(SCORES, (r["word"] for r in words), get_frequency_dict("ro", "best"))
    write(
        output,
        [
            dict(
                word_id=r["word_id"],
                word=r["word"],
                inventory=counts[r["word_id"]][0],
                wordfreq=counts[r["word_id"]][1],
            )
            for r in _read_csv(SCORES, {"word", "word_id"})
        ],
    )


def check_inputs():
    for path, digest in HASHES.items():
        if _sha256(path) != digest:
            raise ValueError(f"Changed input {path.name}")


def replay(output):
    check_inputs()
    rows, report = screen(SCORES, ALT, POS, PAIRS)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "results"
        stage.mkdir()
        write(stage / "flags.csv", rows)
        (stage / "report.json").write_text(json.dumps(report, indent=2) + "\n")
        check_inputs()
        _rename_exclusive(stage, output)


if __name__ == "__main__":
    if len(sys.argv) == 3:
        extract(Path(sys.argv[1]), Path(sys.argv[2]))
    else:
        replay(Path(sys.argv[1]))
