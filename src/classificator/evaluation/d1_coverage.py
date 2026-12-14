"""Coverage only. No human levels or training in this experiment."""

from .d1_documents import document_rules
from .d1_predictions import affine
from .d1_selective import distribution_step
from .judge_comparison import _indexed


def _summary(rows):
    candidates = [r for r in rows if r["signal"] != r["baseline"]]
    return dict(
        n=len(rows),
        no_context=sum(not r["retained"] for r in rows),
        signal_no_context=sum(not r["retained"] for r in candidates),
        signal_no_compatible_pos=sum(r["retained"] > 0 and not r["documents"] for r in candidates),
        two_documents_without_signal=sum(
            r["documents_only"] != r["baseline"] and r["signal"] == r["baseline"] for r in rows
        ),
        baseline4=sum(r["baseline"] == 4 for r in rows),
        compatible_by_count=[sum(r["documents"] == i for r in rows) for i in range(3)],
        **{
            m: sum(r[m] != r["baseline"] for r in rows)
            for m in ("signal", "documents_only", "one_document", "confirmed")
        },
    )


def coverage(source, reviewed, fit):
    saved = _indexed(source, {"word", "wordfreq", "q1", "q2", "q3", "q4", "retained", "documents"})
    if set(fit["train_ids"]) & saved.keys() or any(
        saved.get(k, {}).get("word") != word for k, word in reviewed.items()
    ):
        raise ValueError("Training overlap or invalid review identity")
    rows = []
    for wid, r in saved.items():
        q = [1.0, *(float(r[f"q{i}"]) for i in range(1, 5)), 0.0]
        p = [a - b for a, b in zip(q, q[1:])]
        frequency = float(r["wordfreq"] or 0)
        if not (
            0 <= frequency <= 1
            and all(0 <= v <= 1 for v in p)
            and 0 <= int(r["documents"]) <= int(r["retained"]) <= 2
        ):
            raise ValueError("Invalid frequency, Score distribution or document counts")
        data = affine(
            dict(
                wordfreq=frequency,
                d1_expected=sum(i * v for i, v in enumerate(p, 1)),
                **{f"p_L{i}": v for i, v in enumerate(p, 1)},
            ),
            fit,
        )
        base = data["baseline"]
        _, _, step = distribution_step(data)
        n = int(r["documents"])
        rows.append(
            dict(
                word_id=wid,
                word=r["word"],
                cohort="reviewed" if wid in reviewed else "unlabelled",
                wordfreq=r["wordfreq"],
                retained=int(r["retained"]),
                documents=n,
                d1_calibrated=data["d1_calibrated"],
                **document_rules(base, base + step, n),
            )
        )
    report = {}
    for cohort in ("reviewed", "unlabelled"):
        group = [r for r in rows if r["cohort"] == cohort]
        report[cohort] = dict(
            all=_summary(group),
            missing_wordfreq=_summary([r for r in group if not float(r["wordfreq"] or 0)]),
        )
    return rows, report
