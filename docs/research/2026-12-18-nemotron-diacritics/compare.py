"""Verify the paired request records or replay the public distribution table."""

import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.dataset import _sha256
from classificator.evaluation.judge_comparison import _indexed

HERE = Path(__file__).resolve().parent
PILOT = HERE.parent / "2026-12-18-nemotron"
ALT = HERE.parent / "2026-12-15-ambiguity/alternatives.csv"
pilot = runpy.run_path(str(PILOT / "replay.py"))
design = runpy.run_path(str(HERE / "experiment.py"))
ARMS = design["ARMS"]
P = pilot["P"]
write = pilot["write"]


def project(root, records, target):
    seen = {}
    times = []
    rows = {}
    for wid, arm, q in design["grid"](root):
        key = design["digest"](q)
        if key not in seen:
            path = (
                root / "records" / f"{wid}.json" if arm == "original" else records / f"{key}.json"
            )
            record = json.loads(path.read_text())
            response = record["response"]
            if q != record["request"] or response["model"] != design["MODEL"]:
                raise ValueError("Request or model mismatch")
            score = response["answers"]["ro_score"]
            p = score["probabilities"]
            if (
                score["type"] != "score"
                or set(p) != set("01234")
                or score["legend"] != dict(zip("01234", q["questions"]["ro_score"]["criteria"]))
            ):
                raise ValueError("Invalid response")
            seen[key] = p
            if arm != "original":
                times.append((record["start"], record["end"]))
        row = rows.setdefault(wid, dict(word_id=wid, word=q["state"]["word"]))
        row.update({f"{arm}_{k}": seen[key][str(i)] for i, k in enumerate(P)})
    times.sort()
    if (
        len(times) != 478
        or len(rows) != 200
        or any(a > b for a, b in times)
        or any(t[1] > u[0] for t, u in zip(times, times[1:]))
    ):
        raise ValueError("Unexpected count or concurrent requests")
    write(target, list(rows.values()))


def compare(source, out):
    base = PILOT / "probabilities.csv"
    if (
        _sha256(base) != "835a818a94205dc23c003dca60fd8354d2fd01281ce58fcdda1336cb07d110ab"
        or _sha256(ALT) != "cf18fc3d30bff4a238bf5641abaf2e67093b55ae3eea00c6bb51113a35dc5cb3"
    ):
        raise ValueError("Changed controls")
    controls = _indexed(base, {"word", "defined", *P})
    alt = _indexed(ALT, {"word", "inventory", "wordfreq"})
    scores = _indexed(source, {"word", *(f"{arm}_{k}" for arm in ARMS for k in P)})
    if scores.keys() != controls.keys() or scores.keys() != alt.keys():
        raise ValueError("Incomplete grid")
    for wid, r in scores.items():
        c = controls[wid]
        if (
            r["word"] != c["word"]
            or alt[wid]["word"] != c["word"]
            or any(r["original_" + k] != c[k] for k in P)
        ):
            raise ValueError("Pilot mismatch")
        if c["defined"] == "0" and any(
            r[a + "_" + k] != r[b + "_" + k]
            for a, b in [("original", "pos"), ("spelling", "spelling_pos")]
            for k in P
        ):
            raise ValueError("Identical inputs must reuse predictions")
    with TemporaryDirectory(dir=out.parent) as tmp:
        work = Path(tmp)
        stage = work / "report"
        stage.mkdir()
        merged = {}
        for arm in ARMS:
            inputs = work / f"{arm}.csv"
            write(
                inputs,
                [
                    dict(c, **{k: scores[wid][arm + "_" + k] for k in P})
                    for wid, c in controls.items()
                ],
            )
            pilot["replay"](inputs, work / arm)
            for wid, r in _indexed(
                work / arm / "predictions.csv", {"word", "nemotron", "nemotron_rule"}
            ).items():
                row = merged.setdefault(
                    wid,
                    {
                        k: r[k]
                        for k in (
                            "word_id",
                            "word",
                            "cohort",
                            "human_level",
                            "baseline",
                            "defined",
                            "documents",
                        )
                    },
                )
                row["alternative"] = int(any(int(alt[wid][k]) for k in ("inventory", "wordfreq")))
                row[arm] = r["nemotron"]
                row[arm + "_rule"] = r["nemotron_rule"]
        rows = list(merged.values())
        write(stage / "predictions.csv", rows)
        report = {}
        for cohort in ("150", "50"):
            group = [r for r in rows if r["cohort"] == cohort]
            slices = {
                "all": group,
                "competing": [r for r in group if r["alternative"]],
                "eligible": [r for r in group if r["baseline"] == "4" and r["documents"] == "2"],
                **{f"L{i}": [r for r in group if r["human_level"] == str(i)] for i in (1, 4, 5)},
                **{f"defined_{i}": [r for r in group if r["defined"] == str(i)] for i in (0, 1)},
            }
            report[cohort] = {
                key: {
                    arm + s: pilot["stats"](sub, arm + s, "original" + s)
                    for arm in ARMS
                    for s in ("", "_rule")
                }
                for key, sub in slices.items()
            }
        (stage / "report.json").write_text(json.dumps(report, indent=2) + "\n")
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    (project if len(sys.argv) == 4 else compare)(*map(Path, sys.argv[1:]))
