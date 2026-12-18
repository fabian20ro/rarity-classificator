"""Plan demand only. Never load a model or publish scores."""

from collections import defaultdict, Counter
from importlib.metadata import version
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.ambiguity import spelling_counts
from classificator.evaluation.dataset import _sha256, _write_csv
from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.wordfreq_source import _normalize
from archive import records, read, study, HERE, DOC


def summarize(rows):
    ready = sum(r["action"] == "missing_both" for r in rows)
    return dict(
        forms=len(rows),
        ids=sum(len(r["word_ids"].split("|")) for r in rows),
        signals=Counter(r["signal"] for r in rows),
        archived=Counter(r["archive"] for r in rows),
        actions=Counter(r["action"] for r in rows),
        paired_signal=sum(r["archive"] == "pair" and r["signal"] != "none" for r in rows),
        observed=sum(r["trigger"] == 1 for r in rows),
        partial_ready=sum(bool(r["missing_pos"]) and r["action"] == "missing_both" for r in rows),
        with_score_3=sum(r["signal"] != "none" and r["with_senses"] == 3 for r in rows),
        without_score_4=sum(
            r["archive"] == "pair" and r["signal"] != "none" and r["without"] == 4 for r in rows
        ),
        ready_by_signal=Counter(r["signal"] for r in rows if r["action"] == "missing_both"),
        first_calls=ready,
        full_pair_calls=ready * 2,
    )


def ledger(inventory, index, queue, root, frequencies):
    saved = records(root)
    ids = defaultdict(list)
    human = set()
    for r in read(inventory):
        w = r["word"]
        ids[w].append(r["word_id"])
        if r["decision_source"] == "human":
            human.add(w)
    if human != saved.keys() or any(v[0] not in ids[w] for w, v in saved.items()):
        raise ValueError("Protected forms changed")
    lex = {r["word"]: r for r in read(index / "forms.csv")}
    if lex.keys() != ids.keys():
        raise ValueError("Missing lexical forms")
    covered = defaultdict(set)
    for r in read(index / "senses.csv"):
        if r["pos"] != "N" or r["gender_check"] == "match":
            covered[r["word"]].add(r["pos"])
    freq = {_normalize(k): v for k, v in frequencies.items()}
    alternatives = spelling_counts(inventory, ids, freq)
    decisions = {r["word"]: r for r in read(queue)}
    for w in sorted(ids):
        inv, wf = alternatives[ids[w][0]]
        f = freq.get(w)
        flags = study["signals"](f, inv > 0, wf > 0)
        signal = flags["weak_or_competitor"]
        reason = (
            "absent"
            if f is None
            else "low"
            if flags["low"]
            else "inventory"
            if inv
            else "lexicon_only"
            if wf
            else "none"
        )
        _, before, after = saved.get(w, (None, None, None))
        archive = "pair" if after is not None else "pos_only" if before is not None else "neither"
        action = (
            "protected"
            if w in human
            else "no_signal"
            if not signal
            else "missing_both"
            if covered[w]
            else "needs_senses"
        )
        trigger = int(signal and before == 4 and after == 3) if after is not None else ""
        q = decisions.get(w)
        scope = "outside"
        if q:
            ok = q["observed"] in covered[w]
            if (
                ok != (q["reason"] == "accepted" and q["gender_match"] != "0")
                or not signal
                or w in human
            ):
                raise ValueError("Queue mismatch")
            scope = "eligible" if ok else "blocked"
        yield dict(
            word=w,
            word_ids="|".join(ids[w]),
            exact_frequency=f,
            inventory_alt=inv,
            wordfreq_alt=wf,
            signal=reason,
            covered_pos="|".join(sorted(covered[w])),
            missing_pos="|".join(sorted(set(lex[w]["loc"].split("|")) - covered[w])),
            archive=archive,
            without=before,
            with_senses=after,
            trigger=trigger,
            action=action,
            queue=scope,
        )


def run(root, index, out):
    from wordfreq import get_frequency_dict

    inventory = root / "conservative-export-2026-11-01/export/candidate.csv"
    queue = root / "lexical-index-2026-12-18/index-final/decisions.csv"
    frozen = json.loads((HERE / "inputs.json").read_text())

    def check():
        if (
            version("wordfreq") != "3.1.1"
            or {
                p.name: _sha256(p)
                for p in (inventory, queue, index / "forms.csv", index / "senses.csv")
            }
            != frozen
        ):
            raise ValueError("Changed inputs")

    check()
    rows = list(ledger(inventory, index, queue, root, get_frequency_dict("ro", "best")))
    groups = {
        "inventory": rows,
        "human": [r for r in rows if r["action"] == "protected"],
        "automatic": [r for r in rows if r["action"] != "protected"],
        "queue": [r for r in rows if r["queue"] != "outside"],
        "strict_queue": [r for r in rows if r["queue"] == "eligible"],
    }
    report = {k: summarize(v) for k, v in groups.items()}
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "coverage"
        stage.mkdir()
        for name, subset in [
            ("inventory", rows),
            ("missing", [r for r in rows if r["action"] == "missing_both"]),
        ]:
            path = stage / f"{name}.csv"
            _write_csv(path, list(rows[0]), subset)
            report[path.name] = _sha256(path)
        (stage / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        check()
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
