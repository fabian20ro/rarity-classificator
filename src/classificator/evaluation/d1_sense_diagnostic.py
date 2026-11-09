"""Offline diagnostics of saved semantic choices; no calibration or promotion."""

import json
from decimal import Decimal
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from .dataset import _read_csv, _write_csv, _sha256
from .d1_compatibility import _check_hashes, _save, compatibility_metrics
from .d1_sense import compare_sense_csv


POLICY = dict(
    schema="sense-diagnostic-policy-v1",
    retained_precision_definition="eligible retained / all retained, including unresolved references",
    context_minimum_definition="minimum top-option probability among native occurrences; not a joint posterior",
    probability_below=0.5,
    margin_below=0.1,
    action="hypothetical-compatible-to-unclear-only",
    promotion="none",
    tuning="none; fixed descriptive probes, not validated thresholds",
    probability_bins=[0, 0.25, 0.5, 0.75, 1],
    margin_bins=[0, 0.05, 0.1, 0.2, 1],
    candidate_bins=["0", "1", "2-5", ">5"],
    sense_mass="sum of candidate option probabilities, NOT probability of correct meaning",
)
ARMS = ("control", "pos_mismatch", "probability_lt_0_5", "margin_lt_0_1", "any_signal")


def _bin(value, edges):
    if value == "":
        return "no_inference"
    for lo, hi in zip(edges, edges[1:]):
        if value < hi or hi == edges[-1]:
            return f"[{lo},{hi}" + ("]" if hi == edges[-1] else ")")
    raise ValueError("Invalid distribution value")


def _summarize(rows):
    arms = {}
    initial = [r for r in rows if r["control_prediction"] == "compatible"]
    for name in ARMS:
        retained = [r for r in initial if r[name + "_prediction"] == "compatible"]
        lost = [r for r in initial if r[name + "_prediction"] != "compatible"]
        arms[name] = dict(
            initial_accepted=len(initial),
            retained_accepted=len(retained),
            eligible_lost=sum(r["reference"] == "compatible" for r in lost),
            rejected_removed=sum(r["reference"] == "incompatible" for r in lost),
            unresolved_removed=sum(r["reference"] == "unclear" for r in lost),
            retained_eligible=sum(r["reference"] == "compatible" for r in retained),
            retained_rejected=sum(r["reference"] == "incompatible" for r in retained),
            retained_unresolved=sum(r["reference"] == "unclear" for r in retained),
            retained_precision=sum(r["reference"] == "compatible" for r in retained) / len(retained)
            if retained
            else None,
            metrics=compatibility_metrics(
                [dict(r, prediction=r[name + "_prediction"]) for r in rows]
            ),
        )
    return dict(contexts=len(rows), forms=len({r["word_id"] for r in rows}), arms=arms)


def diagnose_sense_csv(package_dir, campaign_dir, baseline_csv, output_dir):
    package, campaign, out = map(Path, (package_dir, campaign_dir, output_dir))
    if out.exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent, prefix=".sense-diagnostic-") as tmp:
        stage = Path(tmp) / "result"
        stage.mkdir()
        comparison = compare_sense_csv(package, campaign, baseline_csv, stage / "control")
        hashes = {**comparison["inputs"], str(Path(__file__).resolve()): _sha256(Path(__file__))}
        contexts = {
            r["context_id"]: r for r in _read_csv(stage / "control/comparison.csv", {"context_id"})
        }
        links = {
            (r["occurrence_id"], r["sense_index"]): r
            for r in _read_csv(package / "links.csv", {"occurrence_id", "sense_index"})
        }
        observed = {
            r["occurrence_id"]: json.loads(r["token_json"])
            for r in _read_csv(package / "occurrences.csv", {"occurrence_id", "token_json"})
        }
        rows = []
        for saved in _read_csv(campaign / "predictions.csv", {"occurrence_id", "choice"}):
            probs = json.loads(saved["probabilities_json"])
            ordered = sorted(probs.values(), reverse=True)
            selected = None
            if saved["selected_sense_index"] != "":
                selected = links[(saved["occurrence_id"], saved["selected_sense_index"])]
                if selected["sense_sha256"] != saved["selected_sense_sha256"] or selected[
                    "pos_status"
                ] not in {"match", "mismatch", "unclear"}:
                    raise ValueError("Selected sense link differs")
            context = contexts[saved["context_id"]]
            rows.append(
                dict(
                    occurrence_id=saved["occurrence_id"],
                    context_id=saved["context_id"],
                    word_id=saved["word_id"],
                    word=saved["word"],
                    cohort=context["cohort"],
                    reference=context["reference"],
                    status=saved["status"],
                    choice=saved["choice"],
                    candidate_count=int(saved["candidate_count"]),
                    top_probability=ordered[0] if ordered else "",
                    runner_up_probability=ordered[1] if ordered else "",
                    margin=float(Decimal(str(ordered[0])) - Decimal(str(ordered[1])))
                    if ordered
                    else "",
                    decoded_choice_probability=probs.get(saved["choice"], ""),
                    sense_mass=sum(p for key, p in probs.items() if key.startswith("S"))
                    if probs
                    else "",
                    selected_sense_index=saved["selected_sense_index"],
                    selected_sense_sha256=saved["selected_sense_sha256"],
                    observed_pos=(observed[saved["occurrence_id"]] or {}).get("pos", ""),
                    observed_category=(observed[saved["occurrence_id"]] or {}).get("category", ""),
                    selected_pos=json.loads(selected["sense_json"])["pos"] if selected else "",
                    selected_pos_status=selected["pos_status"] if selected else "not_selected",
                    selected_number_status=selected["number_status"]
                    if selected
                    else "not_selected",
                )
            )
        for row in rows:
            row["probability_bin"] = _bin(row["top_probability"], POLICY["probability_bins"])
            row["margin_bin"] = _bin(row["margin"], POLICY["margin_bins"])
            n = row["candidate_count"]
            row["candidate_bin"] = "0" if n == 0 else "1" if n == 1 else "2-5" if n <= 5 else ">5"
        grouped = {}
        for row in rows:
            grouped.setdefault(row["context_id"], []).append(row)
        context_rows = []
        for cid, control in contexts.items():
            own = grouped[cid]
            native = [r for r in own if r["top_probability"] != ""]
            min_p = min((r["top_probability"] for r in native), default="")
            min_margin = min((r["margin"] for r in native), default="")
            signals = dict(
                pos_mismatch=any(r["selected_pos_status"] == "mismatch" for r in own),
                probability_lt_0_5=min_p != "" and min_p < POLICY["probability_below"],
                margin_lt_0_1=min_margin != "" and min_margin < POLICY["margin_below"],
            )
            signals["any_signal"] = any(signals.values())
            row = {k: control[k] for k in ["context_id", "word_id", "word", "cohort", "reference"]}
            row.update(
                occurrences=len(own),
                native_occurrences=len(native),
                max_candidates=max(r["candidate_count"] for r in own),
                min_top_probability=min_p,
                min_margin=min_margin,
                selected_pos_mismatches=sum(r["selected_pos_status"] == "mismatch" for r in own),
                control_prediction=control["hybrid_prediction"],
            )
            for name, flag in signals.items():
                row[name + "_prediction"] = (
                    "unclear"
                    if control["hybrid_prediction"] == "compatible" and flag
                    else control["hybrid_prediction"]
                )
            row.update(
                probability_bin=_bin(min_p, POLICY["probability_bins"]),
                margin_bin=_bin(min_margin, POLICY["margin_bins"]),
                candidate_bin="0"
                if row["max_candidates"] == 0
                else "1"
                if row["max_candidates"] == 1
                else "2-5"
                if row["max_candidates"] <= 5
                else ">5",
            )
            context_rows.append(row)
        _write_csv(stage / "contexts.csv", list(context_rows[0]), context_rows)
        _write_csv(stage / "occurrences.csv", list(rows[0]), rows)
        _check_hashes(hashes)
        report = dict(
            schema="sense-diagnostic-v1",
            inputs=hashes,
            occurrences=len(rows),
            promotion="none",
            policy=POLICY,
            all=_summarize(context_rows),
            cohorts={
                c: _summarize([r for r in context_rows if r["cohort"] == c]) for c in ["150", "50"]
            },
            native_occurrences=sum(r["status"] == "complete" for r in rows),
            automatic_unclear=sum(r["status"] == "no_local_senses" for r in rows),
            occurrence_descriptions={
                c: {
                    key: dict(Counter(str(r[key]) for r in rows if r["cohort"] == c))
                    for key in [
                        "choice",
                        "candidate_bin",
                        "probability_bin",
                        "margin_bin",
                        "selected_pos_status",
                        "selected_number_status",
                    ]
                }
                for c in ["150", "50"]
            },
            strata={
                c: {
                    key: {
                        bucket: _summarize(
                            [r for r in context_rows if r["cohort"] == c and r[key] == bucket]
                        )
                        for bucket in sorted({r[key] for r in context_rows})
                    }
                    for key in ["candidate_bin", "probability_bin", "margin_bin"]
                }
                for c in ["150", "50"]
            },
        )
        _save(stage / "policy.json", POLICY)
        _save(stage / "report.json", report)
        stage.rename(out)
    return report
