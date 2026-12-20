"""Verify the frozen private inventory and prior cache without a server."""

import csv
import json
from pathlib import Path
import runpy
import sys

from classificator.evaluation.dataset import _sha256

HERE = Path(__file__).resolve().parent
prep = runpy.run_path(str(HERE / "prepare.py"))


def verify(root, folder):
    report = json.loads((HERE / "report.json").read_text())
    for name, value in report["sha256"].items():
        if _sha256(folder / name) != value:
            raise ValueError(f"Changed {name}")
    inputs = prep["load"](root)
    records = root / "nemotron-strict-2026-12-18/campaign/responses"
    with (
        (folder / "requests.jsonl").open() as stream,
        (folder / "ledger.csv").open(newline="") as file,
    ):
        line = 0
        for row, form, (status, q, record) in zip(
            csv.DictReader(file), inputs[0], prep["plan"](*inputs), strict=True
        ):
            if (
                row["word"] != form["word"]
                or row["word_ids"] != form["word_ids"]
                or row["status"] != status
            ):
                raise ValueError("Invalid membership")
            if q is None:
                continue
            if row["request"] != prep["digest"](q):
                raise ValueError("Request mismatch")
            if status == "cached":
                path = records / (row["request"] + ".json")
                if _sha256(path) != record or json.loads(path.read_text())["request"] != q:
                    raise ValueError("Invalid archived control")
            else:
                line += 1
                if (
                    int(row["line"]) != line
                    or json.loads(next(stream)) != q
                    or not 0 < int(row["tokens"]) <= 4096 - 512
                ):
                    raise ValueError("Invalid staged request")
        if stream.read() or line != report["status"]["pending"]:
            raise ValueError("Invalid request count")


if __name__ == "__main__":
    verify(*map(Path, sys.argv[1:]))
