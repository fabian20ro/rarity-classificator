"""Contrast saved FineWeb audits with POS support on frozen wordfreq errors."""

from collections import defaultdict, Counter

from .dataset import _read_csv
from .judge_comparison import _indexed


def _status(refs):
    if not refs:
        return "no_context"
    if refs["compatible"]:
        return "supported" if len(refs) == 1 else "mixed"
    return "unresolved" if refs["unclear"] else "all_rejected"


def audit_residual(source, comparison):
    saved = _indexed(source, {"word", "wordfreq", "cohort", "baseline", "relaxed", "human_level"})
    seen = set()
    labels = {"compatible", "incompatible", "unclear"}
    contexts = defaultdict(list)
    for c in _read_csv(
        comparison,
        {
            "context_id",
            "word_id",
            "word",
            "cohort",
            "observed_pos",
            "category_compatibility",
            "reference",
        },
    ):
        cid = c["context_id"]
        parent = saved.get(c["word_id"])
        if (
            not cid
            or cid in seen
            or not parent
            or any(c[k] != parent[k] for k in ("word", "cohort"))
            or c["category_compatibility"] not in labels
            or c["reference"] not in labels
        ):
            raise ValueError("Invalid context identity or outcome")
        seen.add(cid)
        contexts[c["word_id"]].append(c)
    rows = []
    rejected = defaultdict(list)
    for wid, r in saved.items():
        if (
            r["cohort"] not in {"150", "50"}
            or any(r[k] not in set("12345") for k in ("baseline", "relaxed", "human_level"))
            or (r["baseline"] != "4" and r["baseline"] != r["relaxed"])
        ):
            raise ValueError("Invalid frozen score")
        score = int(r["relaxed"])
        delta = score - int(r["human_level"])
        if r["baseline"] == "4":
            continue
        group = contexts[wid]
        refs = Counter(c["reference"] for c in group)
        if len(group) == refs["incompatible"] == 2:
            rejected[r["cohort"]].append(delta)
        if abs(delta) < 2:
            continue
        rows.append(
            dict(
                word_id=wid,
                word=r["word"],
                cohort=r["cohort"],
                wordfreq=r["wordfreq"],
                prediction=score,
                human_level=int(r["human_level"]),
                delta=delta,
                status=_status(refs),
                eligible=refs["compatible"],
                rejected=refs["incompatible"],
                unclear=refs["unclear"],
                observed_pos="|".join(sorted(c["observed_pos"] for c in group)),
                pos_compatible=sum(c["category_compatibility"] == "compatible" for c in group),
                pos_compatible_rejected=sum(
                    c["category_compatibility"] == "compatible" and c["reference"] == "incompatible"
                    for c in group
                ),
            )
        )
    report = {}
    for cohort in ("150", "50"):
        group = [r for r in rows if r["cohort"] == cohort]
        flagged = rejected[cohort]
        report[cohort] = dict(
            n=len(group),
            both_rejected=dict(
                underestimated=sum(d <= -2 for d in flagged),
                within_one=sum(abs(d) <= 1 for d in flagged),
                overestimated=sum(d >= 2 for d in flagged),
            ),
            overestimated=sum(r["delta"] > 0 for r in group),
            statuses=dict(Counter(r["status"] for r in group)),
            pos_compatible_rejected=sum(r["pos_compatible_rejected"] for r in group),
            underestimated=sum(r["delta"] < 0 for r in group),
            true5=sum(r["human_level"] == 5 for r in group),
        )
    return rows, report
