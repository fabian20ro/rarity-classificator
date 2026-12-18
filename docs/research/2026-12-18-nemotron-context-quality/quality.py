"""Private feature extraction, public offline comparison."""

from decimal import Decimal
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.dataset import _sha256
from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.occurrence_evidence import _enough_text, _window

HERE = Path(__file__).resolve().parent
DOC = HERE.parent
prior = runpy.run_path(str(DOC / "2026-12-18-nemotron-confidence/sweep.py"))
read, write = prior["read"], prior["write"]


def extract(root, out):
    sim = runpy.run_path(str(DOC / "2026-12-18-nemotron-simulation/simulate.py"))
    large = root / "nemotron-strict-2026-12-18/simulation/large.csv"
    obs = root / "screen-28145-2026-12-17/pos.csv"
    texts = root / "fineweb-2026-10-26/source/concordances.csv"
    hashes = {
        large: json.loads((DOC / "2026-12-18-nemotron-simulation/report.json").read_text())[
            "large.csv"
        ],
        obs: json.loads((DOC / "2026-12-17-inventory-screen/sources.json").read_text())["pos.csv"],
        texts: "4bc58a2faa75d5be50fdd801676fcc22113a023e14162da241658216dfc34eb1",
    }

    def verify():
        for path, digest in hashes.items():
            if _sha256(path) != digest:
                raise ValueError(f"Changed {path.name}")

    verify()
    targets = {
        (r["word"], r["doc" + slot]): (slot, r["flags" + slot])
        for r in read(large)
        if r["baseline"] == "4" and r["defined"] == "1"
        for slot in ("1", "2")
    }
    rows = []
    for o, c in zip(sim["read"](obs), sim["read"](texts), strict=True):
        key = o["word"], o["document"]
        if key not in targets:
            continue
        slot, flags = targets.pop(key)
        if key != (c["word"], c["sha256"]):
            raise ValueError("Wrong document")
        text = c["context"]
        hits = json.loads(o["occurrences_json"])
        windows = [text[slice(*_window(text, h["start"], h["end"]))] for h in hits]
        if not windows:
            raise ValueError("Missing target")
        rows.append(
            dict(
                word=o["word"], slot=slot, flags=flags, enough=int(all(map(_enough_text, windows)))
            )
        )
    if targets or len(rows) != 100:
        raise ValueError("Incomplete feature grid")
    verify()
    write(out, rows)


def passes(pair, mode):
    if mode == "none":
        return True
    return all(not d["flags"] and (mode == "surface" or d["enough"] == "1") for d in pair)


def replay(out):
    features = HERE / "features.csv"
    if _sha256(features) != (HERE / "features.sha256").read_text().strip():
        raise ValueError("Changed features")
    grid = {(r["word"], r["slot"]): r for r in read(features)}
    with TemporaryDirectory(dir=out.parent) as tmp:
        base = Path(tmp) / "base"
        prior["replay"](base)
        ledger = read(base / "ledger.csv")
        review = prior["pilot"]["AUDIT"] / "review.csv"
        notes = read(review)
        if grid.keys() != {(r["word"], s) for r in notes for s in ("1", "2")}:
            raise ValueError("Wrong document grid")
        results = []
        for mode in ("none", "surface", "strict"):
            blocked = {k for k, d in grid.items() if not passes([d], mode)}
            noise = sum(
                (n["word"], s) in blocked and n["doc" + s] == "noise"
                for n in notes
                for s in ("1", "2")
            )
            for cutoff in (Decimal(0), Decimal("0.90")):
                policy = mode + ("_90" if cutoff else "_only")
                for row in ledger:
                    pair = [grid[row["word"], s] for s in ("1", "2")]
                    row[policy] = (
                        "quality"
                        if not passes(pair, mode)
                        else "confidence"
                        if Decimal(row["probability"]) < cutoff
                        else "keep"
                    )
                metrics = prior["summarize"](
                    [dict(r, keep=int(r[policy] == "keep")) for r in ledger], 21, "keep", 1
                )
                del metrics["metric"], metrics["cutoff"]
                results.append(
                    dict(policy=policy, blocked_docs=len(blocked), noise_blocked=noise, **metrics)
                )
        stage = Path(tmp) / "results"
        stage.mkdir()
        write(stage / "ledger.csv", ledger)
        write(stage / "comparison.csv", results)
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    (extract if len(sys.argv) == 3 else replay)(*map(Path, sys.argv[1:]))
