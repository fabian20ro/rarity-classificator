"""Reproduce the combined analysis. Only aggregate outputs for the optional CoRoLa arm."""

import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from io import TextIOWrapper
from zipfile import ZipFile

from classificator.evaluation.combined_screen import detect, case_signals, simulate
from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.dataset import _sha256, _read_csv

HERE = Path(__file__).resolve().parent
SCORES = HERE.parent / "2026-12-15-d1-gap/results/dec.csv"
FORMS = HERE.parent / "2026-12-16-definite-nouns/results/flags.csv"
CONTEXTS = HERE / "contexts.csv"


def write(path, rows):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def replay(output, archive=None):
    hashes = {
        SCORES: "ba9e72e3a4c0c9b8315cbca1ef40f19745f0696c13489fc01fd44573a754e2c5",
        FORMS: "6d181c221cfd1ebbd1227734dda6e696d4669f2533b5d870d905556c78e7aec5",
        CONTEXTS: "09739c2da4b1d7c2d2d5d12ecc793159dfdefd39b59a14518a25f8167e65c29f",
    }
    if archive:
        hashes[archive] = "fbbffc1ba53ecd34902637cee53baeb915fcebdb467e7359e4011a8710cc3ee9"

    def check():
        for path, digest in hashes.items():
            if _sha256(path) != digest:
                raise ValueError(f"Changed input {path.name}")

    check()
    forms = _read_csv(FORMS, {"word", "cohort"})
    words = {r["word"] for r in forms}
    flags = detect(FORMS, CONTEXTS, dict.fromkeys(words, "insufficient"))
    predictions, report = simulate(SCORES, flags)
    for result in [*flags.values(), *predictions, *report.values()]:
        del result["case"], result["with_case"]
    if archive:
        with ZipFile(archive) as z, z.open("corola_word_freq_all.tsv") as data:
            cases = case_signals(TextIOWrapper(data, encoding="utf-8"), words)
        _, full = simulate(SCORES, detect(FORMS, CONTEXTS, cases))
        for cohort, result in full.items():
            report[cohort].update({k: result[k] for k in ("case", "with_case")})
            report[cohort]["case_insufficient"] = sum(
                cases[r["word"]] == "insufficient" for r in forms if r["cohort"] == cohort
            )
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "results"
        stage.mkdir()
        write(stage / "flags.csv", list(flags.values()))
        write(stage / "predictions.csv", predictions)
        (stage / "report.json").write_text(json.dumps(report, indent=2) + "\n")
        check()
        _rename_exclusive(stage, output)


if __name__ == "__main__":
    replay(*map(Path, sys.argv[1:]))
