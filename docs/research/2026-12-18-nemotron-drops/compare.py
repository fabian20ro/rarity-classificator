"""Offline comparison of native Score with and without lexical senses."""

import csv
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.dataset import _sha256
from classificator.evaluation.d1_publication import _rename_exclusive

ROOT = Path(__file__).resolve().parent.parent
pilot = runpy.run_path(str(ROOT / "2026-12-18-nemotron/replay.py"))


def frozen(path, digest):
    if _sha256(path) != digest:
        raise ValueError(f"Changed input {path.name}")
    with path.open() as stream:
        return list(csv.DictReader(stream))


def pairs():
    grid = frozen(
        ROOT / "2026-12-18-nemotron-diacritics/results/predictions.csv",
        "c91dda188afc436a71fb8422d5b87c9cb152479d91a9e63ec8bb043af2e87797",
    )
    extra = frozen(
        ROOT / "2026-12-18-nemotron-recovered/probabilities.csv",
        "10711258b10a9165c8371e0ed1c831109ff9e868767ed897cf473f5abb1c911b",
    )
    recovered = {r["word_id"]: r for r in extra}
    rows = []
    for r in grid:
        wid = r["word_id"]
        before = int(r["pos"])
        if wid in recovered:
            new = recovered[wid]
            if new["word"] != r["word"] or r["defined"] != "0" or r["pos"] != r["original"]:
                raise ValueError("Invalid recovered control")
            p = [float(new[f"p_L{i}"]) for i in range(1, 6)]
            after = 1 + sum(sum(p[k:]) > 0.5 for k in range(1, 5))
            source = "recovered"
        elif r["defined"] == "1":
            after = int(r["original"])
            source = "initial"
        else:
            continue
        human = int(r["human_level"])
        drop = before - after >= 2
        rows.append(
            dict(
                word_id=wid,
                word=r["word"],
                cohort=r["cohort"],
                source=source,
                human_level=human,
                without=before,
                with_senses=after,
                delta=after - before,
                guarded=before if drop else after,
                fixed=int(abs(before - human) >= 2 > abs(after - human)),
                introduced=int(abs(after - human) >= 2 > abs(before - human)),
            )
        )
    if len({r["word"] for r in rows}) != len(rows) or len(rows) != 153 or len(recovered) != 14:
        raise ValueError("Invalid paired set")
    return rows


def summary(rows):
    stats = pilot["stats"]
    return dict(
        without=stats(rows, "without", "without"),
        with_senses=stats(rows, "with_senses", "without"),
        guarded_vs_with=stats(rows, "guarded", "with_senses"),
    )


def compare(out):
    rows = pairs()
    report = {}
    for cohort in ("150", "50", "all"):
        group = [r for r in rows if cohort == "all" or r["cohort"] == cohort]
        report[cohort] = {
            key: summary(subset)
            for key, subset in {
                "all": group,
                "drop_ge2": [r for r in group if r["delta"] <= -2],
                "drop_one": [r for r in group if r["delta"] == -1],
                "rise": [r for r in group if r["delta"] > 0],
                "initial": [r for r in group if r["source"] == "initial"],
                "recovered": [r for r in group if r["source"] == "recovered"],
                **{f"L{i}": [r for r in group if r["human_level"] == i] for i in range(1, 6)},
            }.items()
        }
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "results"
        stage.mkdir()
        pilot["write"](stage / "pairs.csv", rows)
        (stage / "report.json").write_text(json.dumps(report, indent=2) + "\n")
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    compare(Path(sys.argv[1]))
