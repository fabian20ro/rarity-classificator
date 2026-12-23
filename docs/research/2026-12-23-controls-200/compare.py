"""Join labels only after extraction. No tuning or prediction generation."""

import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

from classificator.evaluation.dataset import _sha256

root, work, out = map(Path, sys.argv[1:])
here = Path(__file__).resolve().parents[1]
if not __debug__:
    raise RuntimeError("Assertions required")


def read(p, pin=None):
    if pin:
        assert _sha256(p) == pin
    with p.open(newline="") as f:
        return list(csv.DictReader(f))


def keyed(rows):
    d = {r["word"]: r for r in rows}
    assert len(d) == len(rows)
    return d


def save(name, rows):
    with (out / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


forms = keyed(read(out / "forms.csv"))
paths = read(out / "paths.csv")
refs = keyed(
    read(
        here / "2026-12-22-final-audit/results/predictions.csv",
        "c2030cf0d175e8bbac44bb2939d5de3b9a8d102dd7b6279ab7cc37c14cf3c0ff",
    )
)
signals = keyed(
    read(
        here / "2026-12-22-spelling-fallback/results/exposed.csv",
        "d64ef7d80c5164fdc43366c9f553036cec62e7548a26e0cedeb4eb55b797a4ad",
    )
)
audit = read(
    root / "usage-evidence-2026-11-08/package/contexts.csv",
    "d56ea71ab8b125f879e9e4341c8146c12eca43acec09ffd16dd7f21882d4d72f",
)
docs = read(
    work / "docs.csv",
    "97775fed38687f4ab6f6aee3e6884f2697175ca9d99d79974456211dc98d837c",
)
assert len(docs) == len(audit) == 321
assert {(r["word"], r["document"], r["context"]) for r in docs} == {
    (r["word"], r["document_sha256"], r["context"]) for r in audit
}
assert forms.keys() == refs.keys() and Counter(r["cohort"] for r in refs.values()) == {
    "150": 150,
    "50": 50,
}
verdict = defaultdict(Counter)
for r in audit:
    verdict[r["word"]][r["decision"]] += 1
rows = []
for w, f in forms.items():
    ref = refs[w]
    n = int(f["shared"])
    ids = set(filter(None, f["documents"].split("|")))
    assert sum(verdict[w].values()) == len(ids)
    if n or f["phrase_ids"]:
        assert len(ids) == 2
        for field, status in [
            ("common_ids", {"candidate", "literal"}),
            ("phrase_ids", {"phrase"}),
        ]:
            matches = {
                p["sense"]
                for p in paths
                if p["word"] == w
                and p["status"] in status
                and set(p["documents"].split("|")) == ids
                and p["source_ids"]
            }
            assert matches == set(filter(None, f[field].split("|")))
    group = "unique" if n == 1 else "multiple" if n else "none"
    flags = signals.get(w, {}).get("signals", "").split("|")
    rows.append(
        dict(
            word=w,
            cohort=ref["cohort"],
            group=group,
            phrase=int(bool(f["phrase_ids"])),
            docs=len(ids),
            eligible=verdict[w]["eligible"],
            rejected=verdict[w]["rejected"],
            unresolved=verdict[w]["unresolved"],
            absent=ref["has_frequency"] == "0",
            original_gate="corola_1" in flags,
            spelling="stronger" in flags,
            base=int(ref["final_oof"]),
            frozen=int(ref["final_frozen"]),
            truth=int(ref["truth"]),
        )
    )
save("controls.csv", rows)
stats = []
effects = []
changes = []
for cohort in ("150", "50"):
    batch = [r for r in rows if r["cohort"] == cohort]
    for g in ["all", "none", "unique", "multiple", "phrase"]:
        sub = [
            r
            for r in batch
            if g in ("all", r["group"]) or (g == "phrase" and r["phrase"])
        ]
        stats.append(
            dict(
                cohort=cohort,
                group=g,
                n=len(sub),
                severe=sum(abs(r["base"] - r["truth"]) >= 2 for r in sub),
                eligible_pair=sum(r["eligible"] == 2 for r in sub),
                any_rejected=sum(r["rejected"] > 0 for r in sub),
                unresolved_only_or_mixed=sum(
                    r["unresolved"] > 0 and not r["rejected"] for r in sub
                ),
                docs=sum(r["docs"] for r in sub),
                rejected_docs=sum(r["rejected"] for r in sub),
            )
        )
    for base in ("base", "frozen"):
        for rule in [
            "unique",
            "multiple",
            "phrase",
            "union",
            "old_fallback",
            "old_filtered",
            "old_combined",
            "combined_filtered",
        ]:
            stats_row = Counter()
            for r in batch:
                b, t = r[base], r["truth"]
                evidence = r["group"] != "none" or r["phrase"]
                hit = {
                    "unique": r["group"] == "unique",
                    "multiple": r["group"] == "multiple",
                    "phrase": r["phrase"],
                    "union": evidence,
                    "old_fallback": r["original_gate"],
                    "old_filtered": r["original_gate"] and evidence,
                    "old_combined": r["original_gate"],
                    "combined_filtered": r["original_gate"] and evidence,
                }[rule]
                p = 3 if b == 4 and r["absent"] and hit else b
                if (
                    rule in ("old_combined", "combined_filtered")
                    and r["spelling"]
                    and b < 4
                ):
                    p = b + 1
                a, z = abs(b - t), abs(p - t)
                stats_row.update(
                    changed=int(b != p),
                    before=int(a >= 2),
                    after=int(z >= 2),
                    fixed=int(a >= 2 > z),
                    added=int(z >= 2 > a),
                    closer=int(z < a),
                    worse=int(z > a),
                    exact_lost=int(a == 0 < z),
                    exact_gain=int(z == 0 < a),
                )
                if b != p:
                    changes.append(
                        dict(
                            cohort=cohort,
                            baseline=base,
                            rule=rule,
                            word=r["word"],
                            before=b,
                            after=p,
                            truth=t,
                            delta=z - a,
                        )
                    )
            assert (
                stats_row["before"] - stats_row["fixed"] + stats_row["added"]
                == stats_row["after"]
            )
            effects.append(dict(cohort=cohort, baseline=base, rule=rule, **stats_row))
save("strata.csv", stats)
save("effects.csv", effects)
save("changes.csv", changes)
