"""Rebuild private sense coverage for every LOC-backed inventory form."""

import json
from pathlib import Path
import runpy
import sys
from classificator.evaluation.dataset import _sha256
from classificator.evaluation.lexical_index import export_index
from classificator.evaluation.local_evidence import _loc

HERE = Path(__file__).resolve().parent
AUDIT = HERE.parent / "2026-12-18-lexical-audit"
audit = runpy.run_path(str(AUDIT / "audit.py"))


def extract(root, rebus, output):
    inventory = root / "conservative-export-2026-11-01/export/candidate.csv"
    locfile = root / "independent-evidence-2026-10-30/inputs/loc.txt"
    paths = {
        "candidate.csv": inventory,
        "loc.txt": locfile,
        "cache-ledger.csv": root / "local-source-audit-2026-10-24/cache-ledger.csv",
    }
    for pack in ["review-remaining", "review-consolidated"]:
        paths[pack] = root / "pilot-2026-10-17" / pack / "sources/manifest.json"
    frozen = json.loads((AUDIT / "inputs.json").read_text())
    frozen.update(
        json.loads((HERE.parent / "2026-12-17-inventory-screen/sources.json").read_text())
    )

    def check():
        for key, path in paths.items():
            if _sha256(path) != frozen[key]:
                raise ValueError(f"Changed input {key}")

    check()
    words = {r["word"] for r in audit["read"](inventory)}
    loc = _loc(locfile)
    targets = {w: loc[w] for w in words & loc.keys()}
    print(len(words), len(targets), flush=True)

    def pages():
        yield from audit["pages"](root, rebus)
        check()

    export_index(targets, pages(), output, raw_pos=_loc(locfile, collapse=False))


if __name__ == "__main__":
    extract(*map(Path, sys.argv[1:]))
