"""Private archive reader shared with the source audit."""

import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from classificator.evaluation.dataset import _sha256
from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.lexical_index import scan_pages
from classificator.evaluation.local_evidence import _loc

HERE = Path(__file__).resolve().parent
AUDIT = HERE.parent / "2026-12-18-lexical-audit"
audit = runpy.run_path(str(AUDIT / "audit.py"))


def prepare(root, reb, out):
    queue = root / "screen-28145-2026-12-17/results/need-score.csv"
    locfile = root / "independent-evidence-2026-10-30/inputs/loc.txt"
    paths = {
        p.name: p
        for p in (
            queue,
            locfile,
            root / "local-source-audit-2026-10-24/cache-ledger.csv",
            audit["PILOT"],
        )
    }
    for pack in ["review-remaining", "review-consolidated"]:
        paths[pack] = root / "pilot-2026-10-17" / pack / "sources/manifest.json"
    frozen = json.loads((AUDIT / "inputs.json").read_text())

    def check():
        for key, path in paths.items():
            if _sha256(path) != frozen[key]:
                raise ValueError(f"Changed input {key}")

    check()
    loc = _loc(locfile)
    rows = audit["read"](queue)
    targets = {r["word"] for r in rows}
    pilot = {r["word"] for r in audit["read"](audit["PILOT"]) if r["defined"] == "0"}
    if len(targets) != 9419 or len(pilot) != 61 or pilot & targets:
        raise ValueError("Unexpected grid")
    words = targets | pilot
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "scan"
        stage.mkdir()
        with (stage / "witnesses.jsonl").open("x") as stream:
            for row in scan_pages({w: loc[w] for w in words}, audit["pages"](root, reb)):
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        check()
        audit["export"](
            stage / "targets.csv",
            [dict(word=w, loc_pos="|".join(sorted(loc[w]))) for w in sorted(words)],
        )
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
