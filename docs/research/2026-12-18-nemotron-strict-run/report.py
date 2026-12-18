"""Publish a private CSV and aggregate counts from a complete, verified run."""

from collections import Counter
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.dataset import _sha256, _write_csv
from run import load_grid, replay


def summary(rows):
    controls = Counter(str(r["control"]) for r in rows if r["control"] != "")
    return dict(
        forms=len(rows),
        defined=Counter(str(r["defined"]) for r in rows),
        controls=controls,
        calls=len(rows) + sum(controls.values()),
        skipped_controls=len(rows) - sum(controls.values()),
        triggers=sum(r["trigger"] for r in rows),
    )


def export(folder, work, out):
    queue = load_grid(folder)
    results = replay(folder, work, queue)
    rows = []
    for r, q in zip(results, queue, strict=True):
        row = dict(**r, word_ids=q["word_ids"], observed=q["observed"], senses=q["senses"])
        for arm in ("defined", "control"):
            if r[arm] == "":
                continue
            path = work / "responses" / (q[arm] + ".json")
            record = json.loads(path.read_text())
            p = record["response"]["answers"]["ro_score"]["probabilities"]
            row.update({arm + "_request": q[arm], arm + "_record": _sha256(path)})
            row.update({arm + f"_p_L{i + 1}": p[str(i)] for i in range(5)})
        rows.append(row)
    report = dict(
        total=summary(rows),
        pilot=summary(rows[:10]),
        by_pos={
            pos: summary([r for r in rows if r["observed"] == pos])
            for pos in sorted({r["observed"] for r in rows})
        },
        inventory_ids=sum(len(r["word_ids"].split("|")) for r in rows),
        trigger_ids=sum(len(r["word_ids"].split("|")) for r in rows if r["trigger"]),
        upload_allowed=False,
    )
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "report"
        stage.mkdir()
        headers = list(dict.fromkeys(k for r in rows for k in r))
        for filename, subset in [
            ("predictions.csv", rows),
            ("triggers.csv", [r for r in rows if r["trigger"]]),
        ]:
            _write_csv(stage / filename, headers, subset)
            report[filename] = _sha256(stage / filename)
        (stage / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    export(*map(Path, sys.argv[1:]))
