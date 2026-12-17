"""Publish a private exact-form index and a non-text coverage report."""

from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.dataset import _sha256
from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.lexical_index import index_records
from prepare import HERE, audit, AUDIT
from classificator.evaluation.local_evidence import _loc

read = audit["read"]
POS = dict(audit["POS"], interjection="I")


def run(root, scan, out):
    queue = root / "screen-28145-2026-12-17/results/need-score.csv"
    verified = root / "lexical-audit-2026-12-18/verified/candidates/forms.csv"
    locfile = root / "independent-evidence-2026-10-30/inputs/loc.txt"
    paths = [locfile, queue, verified, scan / "targets.csv", scan / "witnesses.jsonl"]
    frozen = json.loads((HERE / "scan.json").read_text())

    frozen["loc.txt"] = json.loads((AUDIT / "inputs.json").read_text())["loc.txt"]

    def check():
        if {p.name: _sha256(p) for p in paths} != frozen:
            raise ValueError("Changed index inputs")

    check()
    raw = _loc(locfile, collapse=False)
    targets = {r["word"]: set(r["loc_pos"].split("|")) for r in read(scan / "targets.csv")}
    candidates = {r["word"]: r for r in read(queue)}
    prior = {r["word"]: r for r in read(verified)}
    if prior.keys() != {w for w, r in candidates.items() if r["dex"] != "usable"}:
        raise ValueError("Wrong recovery cohort")
    observed = {}
    for word, row in candidates.items():
        a, b = row["observations"].split("|")
        if (
            a != b
            or row["matches"] != "compatible|compatible"
            or targets[word] != set(row["loc_pos"].split("|"))
        ):
            raise ValueError("Invalid observed POS")
        observed[word] = POS[a]
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "index"
        stage.mkdir()
        by_word = defaultdict(list)
        with (scan / "witnesses.jsonl").open() as stream:
            for line in stream:
                row = json.loads(line)
                by_word[row["word"]].append(row)
        report = {"upload_allowed": False}
        for name, words in [
            ("queue", set(candidates)),
            ("pilot", targets.keys() - candidates.keys()),
        ]:
            folder = stage / name
            index_records(
                {w: targets[w] for w in words},
                (r for w in sorted(words) for r in by_word[w]),
                folder,
                raw_pos=raw,
                observed=observed if name == "queue" else None,
            )
            forms = read(folder / "forms.csv")
            senses = read(folder / "senses.csv")
            sources = read(folder / "sources.csv")
            excluded = read(folder / "excluded.csv")
            report[name] = dict(
                forms=len(forms),
                senses=len(senses),
                sources=len(sources),
                exclusions=Counter(r["status"] for r in excluded),
                status=Counter(r["status"] for r in forms),
                sha256={p.name: _sha256(p) for p in folder.glob("*.csv")},
            )
            if name == "pilot":
                continue
            decisions = []
            for r in forms:
                w = r["word"]
                if w in prior:
                    old = prior[w]
                    if old["observed"] != r["observed"] or old["loc"] != r["loc"]:
                        raise ValueError("Changed audit POS")
                    cohort = (
                        "recovered" if r["observed"] in old["covered"].split("|") else "remaining"
                    )
                else:
                    cohort = "previous"
                reason = (
                    "accepted"
                    if r["status"] == "supported"
                    else "outside_loc"
                    if observed[w] not in targets[w]
                    else r["status"]
                )
                decisions.append(
                    dict(**r, word_ids=candidates[w]["word_ids"], cohort=cohort, reason=reason)
                )
            audit["export"](stage / "decisions.csv", decisions)
            report["decisions_sha256"] = _sha256(stage / "decisions.csv")
            report["cohorts"] = {}
            for cohort in ("previous", "recovered", "remaining"):
                group = [r for r in decisions if r["cohort"] == cohort]
                report["cohorts"][cohort] = dict(
                    n=len(group),
                    gender_review=sum(r["gender_match"] == "0" for r in group),
                    reasons=Counter(r["reason"] for r in group),
                    accepted_pos=Counter(r["observed"] for r in group if r["reason"] == "accepted"),
                    partial_accepted=sum(
                        bool(r["missing"]) for r in group if r["reason"] == "accepted"
                    ),
                )
        (stage / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        check()
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
