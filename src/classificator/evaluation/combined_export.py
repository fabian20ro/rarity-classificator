"""Offline-only decisions. Preserve human references after simulating both rules."""

from .d1_documents import confirmed_downstep
from .judge_comparison import _indexed


def simulate_export(scores, features, flags, controls):
    identity = {"word", "wordfreq", "retained", "documents"}
    saved = _indexed(scores, identity | {"cohort", "baseline", "d1_calibrated"})
    signals = _indexed(features, identity | {"q2", "q3"})
    alerts = _indexed(flags, {"word", "cohort", "remaining", "status"})
    reviews = {
        k: r
        for k, r in _indexed(
            controls, {"word", "cohort", "human_level", "baseline", "spelling"}
        ).items()
        if r["cohort"] == "50"
    }
    if (
        signals.keys() != saved.keys()
        or len({r["word"] for r in saved.values()}) != len(saved)
        or reviews.keys() != {k for k, r in saved.items() if r["cohort"] == "reviewed"}
        or alerts.keys() & saved.keys() != {k for k, r in saved.items() if r["wordfreq"]}
    ):
        raise ValueError("Mismatched evidence or reference grid")
    rows = []
    for wid, r in saved.items():
        f = signals[wid]
        base = int(r["baseline"])
        level = int(r["d1_calibrated"])
        docs = int(r["documents"])
        margin = float(f["q3"]) - (1 - float(f["q2"]))
        alert = alerts.get(wid, {})
        if (
            any(r[k] != f[k] for k in identity)
            or not 0 <= docs <= int(r["retained"]) <= 2
            or not 0 <= float(f["q3"]) <= float(f["q2"]) <= 1
            or not 1 <= level <= 5
            or r["cohort"] not in {"reviewed", "unlabelled"}
            or (not r["wordfreq"] and base != 4)
        ):
            raise ValueError("Invalid frozen evidence")
        if r["wordfreq"]:
            if (
                not 0 < float(r["wordfreq"]) <= 1
                or not 1 <= base <= 3
                or alert["word"] != r["word"]
                or alert["cohort"] != ("50" if wid in reviews else "unlabelled")
                or alert["remaining"] not in {"0", "1"}
                or (alert["status"] == "supported" and alert["remaining"] == "1")
            ):
                raise ValueError("Invalid spelling signal")
            automatic = base + int(alert["remaining"])
            reason = "spelling_pos" if automatic != base else "wordfreq"
        else:
            automatic = confirmed_downstep(base, level, margin, docs)
            reason = "d1_documents" if automatic != base else "fallback"
        human = int(reviews[wid]["human_level"]) if wid in reviews else ""
        if wid in reviews and (
            not 1 <= human <= 5
            or reviews[wid]["word"] != r["word"]
            or int(reviews[wid]["baseline"]) != base
            or int(reviews[wid]["spelling"]) != automatic
        ):
            raise ValueError("Reviewed prediction does not match control")
        final = human or automatic
        gap = ""
        if not r["wordfreq"] and docs < 2:
            gap = ("no_context", "single_context", "no_matching_pair")[int(r["retained"])]
        rows.append(
            dict(
                word_id=wid,
                word=r["word"],
                cohort=r["cohort"],
                baseline=base,
                wordfreq=r["wordfreq"],
                retained=r["retained"],
                documents=docs,
                d1_calibrated=level,
                lower_margin=-margin,
                remaining_flag=alert.get("remaining", ""),
                evidence_gap=gap,
                morphology=alert.get("status", ""),
                automatic=automatic,
                automatic_source=reason,
                automatic_delta=automatic - base,
                human_level=human,
                final=final,
                final_source="human" if human else reason,
                final_delta=final - base,
            )
        )
    return rows


def inventory_forms(inventory, fineweb):
    saved = _indexed(inventory, {"word", "baseline_level", "decision_source"})
    counts = _indexed(fineweb, {"word", "document_count"})
    if saved.keys() != counts.keys():
        raise ValueError("Incomplete inventory")
    forms = {}
    for wid, r in saved.items():
        word = r["word"]
        n = int(counts[wid]["document_count"])
        item = (r["decision_source"], int(r["baseline_level"]), n)
        if (
            word != counts[wid]["word"]
            or n < 0
            or item[0] not in {"human", "baseline"}
            or item[1] not in range(1, 5)
            or forms.setdefault(word, item) != item
        ):
            raise ValueError("Inconsistent inventory")
    return saved, forms


def inventory_scope(inventory, fineweb, sample):
    saved, forms = inventory_forms(inventory, fineweb)
    fallback = {
        w for w, (source, base, n) in forms.items() if source == "baseline" and base == 4 and n >= 2
    }
    observed = {w for w, (source, base, n) in forms.items() if source == "baseline" and base != 4}
    return dict(
        records=len(saved),
        forms=len(forms),
        human=sum(source == "human" for source, _, _ in forms.values()),
        fallback_two_documents=len(fallback),
        outside_sample=len(fallback - sample),
        observed=len(observed),
        observed_outside_sample=len(observed - sample),
        observed_two_documents=sum(forms[w][2] >= 2 for w in observed),
        fallback_without_pair=sum(
            source == "baseline" and base == 4 and n < 2 for source, base, n in forms.values()
        ),
    )
