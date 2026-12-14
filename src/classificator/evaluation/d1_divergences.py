"""Diagnostic only. Neither GPT nor corpus support is a reference label."""

from collections import Counter
from statistics import median
import json
from .d1_observed_pos import _categories

from .judge_comparison import _indexed


def divergences(source):
    saved = _indexed(
        source,
        {"word", "cohort", "documents", "baseline", "documents_only", "signal", "d1_calibrated"},
    )
    return {
        k: r
        for k, r in saved.items()
        if r["cohort"] == "unlabelled"
        and r["baseline"] == r["signal"] == "4"
        and r["documents_only"] == "3"
        and r["documents"] == "2"
    }


def audit(source, evidence):
    selected = divergences(source)
    inputs = _indexed(
        evidence,
        {
            "word",
            "q2",
            "q3",
            "gpt",
            "lexical",
            "distinct_passages",
            "distinct_hosts",
            "corola_count",
        },
    )
    if selected.keys() != inputs.keys():
        raise ValueError("Evidence must cover exactly the selected IDs")
    rows = []
    counts = []
    for wid, r in selected.items():
        item = inputs[wid].copy()
        if (
            item["word"] != r["word"]
            or item["gpt"] not in set("12345")
            or r["d1_calibrated"] not in set("12345")
            or item["distinct_hosts"] not in {"1", "2"}
            or item["distinct_passages"] not in {"1", "2"}
            or not item["corola_count"].isdecimal()
            or item["lexical"] not in {"unknown", "restricted", "mixed", "unmarked"}
        ):
            raise ValueError("Invalid identity or evidence")
        counts.append(int(item.pop("corola_count")))
        level = int(r["d1_calibrated"])
        q2, q3 = float(item.pop("q2")), float(item.pop("q3"))
        if not 0 <= q3 <= q2 <= 1:
            raise ValueError("Invalid survival probabilities")
        lower = int((1 - q2) - q3 >= 0.10)
        if level <= 2 and lower:
            raise ValueError("Inconsistent frozen decision")
        rows.append(
            dict(
                **item,
                lower_support=lower,
                d1_calibrated=level,
                blocker="gap" if level > 2 else "margin",
            )
        )
    strong = [i for i, r in enumerate(rows) if int(r["gpt"]) <= 2]
    distinct = [
        i
        for i in strong
        if counts[i] > 0 and rows[i]["distinct_passages"] == rows[i]["distinct_hosts"] == "2"
    ]
    report = dict(
        n=len(rows),
        gpt_1_2=len(strong),
        distinct_with_corola_and_gpt_1_2=len(distinct),
        lexical_among_distinct_gpt_1_2=dict(Counter(rows[i]["lexical"] for i in distinct)),
        corola_median_by_gpt={
            k: median(c for c, r in zip(counts, rows) if r["gpt"] == k)
            for k in sorted({r["gpt"] for r in rows})
        },
        lower_support_by_gpt=dict(Counter(r["gpt"] for r in rows if r["lower_support"])),
        gpt_d1_gap_ge2=sum(abs(int(r["gpt"]) - r["d1_calibrated"]) >= 2 for r in rows),
        blocker_by_gpt={
            k: dict(Counter(r["blocker"] for r in rows if r["gpt"] == k))
            for k in sorted({r["gpt"] for r in rows})
        },
        corola_observed=sum(c > 0 for c in counts),
        corola_median=median(counts),
        **{
            field: dict(Counter(r[field] for r in rows))
            for field in (
                "gpt",
                "lexical",
                "blocker",
                "d1_calibrated",
                "distinct_passages",
                "distinct_hosts",
            )
        },
    )
    return rows, report


def _restrictions(value, pos):
    senses = [s for s in value["senses"] if pos in _categories([s["pos"]])["categories"]]
    if not senses or any("usage_labels" not in s for s in senses):
        return "unknown"
    marked = [
        bool(s["number_restriction"])
        or any(
            set(label.casefold().split()) & {"regional", "învechit", "rar", "livresc"}
            for label in s["usage_labels"]
        )
        for s in senses
    ]
    return "restricted" if all(marked) else "mixed" if any(marked) else "unmarked"


def lexical_flags(path, observations):
    source = _indexed(path, {"word", "evidence_json"})
    result = {}
    for wid, (word, pos) in observations.items():
        if source.get(wid, {}).get("word") != word:
            raise ValueError("Invalid lexical identity")
        result[wid] = _restrictions(json.loads(source[wid]["evidence_json"]), pos)
    return result
