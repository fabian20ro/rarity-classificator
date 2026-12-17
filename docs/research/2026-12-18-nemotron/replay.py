"""Offline comparison. Optionally project private records to label-free CSV."""

import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.d1_calibration import evaluate_d1_calibration
from classificator.evaluation.d1_documents import confirmed_downstep
from classificator.evaluation.d1_selective import distribution_step
from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.dataset import _sha256
from classificator.evaluation.judge_comparison import _indexed

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "2026-12-14-d1-selective/nov-predictions.csv"
GAP = HERE.parent / "2026-12-15-d1-gap/results/nov.csv"
MODEL = "nvidia-nemotron-3.5-decision-8b"
P = [f"p_L{i}" for i in range(1, 6)]


def write(path, rows):
    with path.open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def controls():
    if (
        _sha256(OLD) != "5af673b3104e953fadf1fb371e6fcd2798bc603af82f58a79fe94b53409daaa9"
        or _sha256(GAP) != "5dd2bb87456b512314f858e2e52e999b40dbc35f84f4e2b8553d17ccb2486bba"
    ):
        raise ValueError("Changed comparison inputs")
    return _indexed(OLD, {"word", *P}), _indexed(GAP, {"word", "documents", "relaxed"})


def original(root, wid, row):
    run = (
        "omni-few-shot-2026-10-30/campaigns/control"
        if row["cohort"] == "150"
        else "omni-1000-2026-11-07/campaign"
    )
    saved = json.loads((root / run / "records" / f"{wid}-ro_score.json").read_text())
    payload = saved["request"]
    p = json.loads(saved["response"])["answers"]["ro_score"]["probabilities"]
    if payload["state"]["word"] != row["word"] or any(
        abs(p[str(i)] - float(row[k])) > 1e-8 for i, k in enumerate(P)
    ):
        raise ValueError("Wrong D1 control")
    return dict(payload, model=MODEL)


def project(root, records, target):
    old, _ = controls()
    rows = []
    times = []
    for wid, r in old.items():
        d = json.loads((records / f"{wid}.json").read_text())
        q = original(root, wid, r)
        if q != d["request"] or d["response"]["model"] != MODEL:
            raise ValueError("Changed prompt or model")
        times.append((d["start"], d["end"]))
        score = d["response"]["answers"]["ro_score"]
        p = score["probabilities"]
        if (
            score["type"] != "score"
            or score["legend"] != dict(zip("01234", q["questions"]["ro_score"]["criteria"]))
            or set(p) != set("01234")
        ):
            raise ValueError("Wrong Score response")
        rows.append(
            dict(
                word_id=wid,
                word=r["word"],
                defined=int(any(s["definition"].strip() for s in q["state"]["evidence"]["senses"])),
                **{k: p[str(i)] for i, k in enumerate(P)},
            )
        )
    times.sort()
    if any(a > b for a, b in times) or any(t[1] > u[0] for t, u in zip(times, times[1:])):
        raise ValueError("Overlapping requests")
    write(target, rows)


def stats(rows, method, control):
    errors = [abs(int(r[method]) - int(r["human_level"])) for r in rows]
    prev = [abs(int(r[control]) - int(r["human_level"])) for r in rows]
    return dict(
        n=len(rows),
        severe=sum(e >= 2 for e in errors),
        exact=errors.count(0),
        mae=sum(errors) / len(rows) if rows else None,
        fixed=sum(a >= 2 > b for a, b in zip(prev, errors)),
        introduced=sum(a < 2 <= b for a, b in zip(prev, errors)),
    )


def replay(source, out):
    old, gaps = controls()
    scores = _indexed(source, {"word", "defined", *P})
    if scores.keys() != old.keys() or any(
        scores[k]["word"] != r["word"] or scores[k]["defined"] not in {"0", "1"}
        for k, r in old.items()
    ):
        raise ValueError("Invalid prediction grid")
    with TemporaryDirectory(dir=out.parent) as tmp:
        work = Path(tmp)
        stage = work / "report"
        stage.mkdir()
        features = [
            dict(
                {
                    k: r[k]
                    for k in (
                        "word_id",
                        "word",
                        "cohort",
                        "group",
                        "fold",
                        "wordfreq",
                        "historical_baseline",
                    )
                },
                **{k: scores[wid][k] for k in P},
            )
            for wid, r in old.items()
        ]
        write(work / "features.csv", features)
        write(
            work / "refs.csv",
            [{k: r[k] for k in ("word_id", "word", "human_level")} for r in old.values()],
        )
        manifest = json.loads((HERE.parent / "2026-12-14-d1-replay/inputs.json").read_text())
        manifest["features_sha256"] = _sha256(work / "features.csv")
        (work / "inputs.json").write_text(json.dumps(manifest))
        evaluate_d1_calibration(work, work / "refs.csv", work / "fit")
        fitted = _indexed(work / "fit/predictions.csv", {"word", *P})
        rows = []
        for wid, r in old.items():
            n = fitted[wid]
            g = gaps[wid]
            if (
                n["baseline"] != g["baseline"]
                or n["word"] != g["word"]
                or n["human_level"] != g["human_level"]
            ):
                raise ValueError("Control mismatch")
            rule = confirmed_downstep(
                int(n["baseline"]),
                int(n["d1_calibrated"]),
                distribution_step(n)[1],
                int(g["documents"]),
            )
            rows.append(
                dict(
                    word_id=wid,
                    word=r["word"],
                    cohort=r["cohort"],
                    defined=scores[wid]["defined"],
                    documents=g["documents"],
                    human_level=g["human_level"],
                    baseline=g["baseline"],
                    d1=r["d1_native"],
                    nemotron=n["d1_native"],
                    d1_fit=r["d1_calibrated"],
                    nemotron_fit=n["d1_calibrated"],
                    d1_rule=g["relaxed"],
                    nemotron_rule=rule,
                )
            )
        write(stage / "predictions.csv", rows)
        report = {}
        for cohort in ("150", "50"):
            group = [r for r in rows if r["cohort"] == cohort]
            slices = {
                "all": group,
                **{f"L{i}": [r for r in group if r["human_level"] == str(i)] for i in (1, 4, 5)},
                **{f"defined_{i}": [r for r in group if r["defined"] == str(i)] for i in (0, 1)},
            }
            methods = dict(
                baseline="baseline",
                d1="baseline",
                nemotron="d1",
                d1_fit="baseline",
                nemotron_fit="d1_fit",
                d1_rule="baseline",
                nemotron_rule="d1_rule",
            )
            report[cohort] = {
                key: {m: stats(sub, m, c) for m, c in methods.items()}
                for key, sub in slices.items()
            }
        (stage / "report.json").write_text(json.dumps(report, indent=2) + "\n")
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    (project if len(sys.argv) == 4 else replay)(*map(Path, sys.argv[1:]))
