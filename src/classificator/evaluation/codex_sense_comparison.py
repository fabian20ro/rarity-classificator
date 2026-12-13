"""Offline native-receipt comparison of GPT single-sense labels with frozen D1."""

import json
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from .codex_sense_pairs import collect_pairs_csv
from .d1_compatibility import compatibility_metrics
from .d1_context_axes import aggregate_axes
from .d1_sense import sense_inputs
from .d1_sense_pairs import compare_pairs_csv as compare_d1
from .d1_sense_pairs import pair_inputs
from .dataset import _read_csv, _sha256, _write_csv
from .semantic_campaign import _check_hashes, _save


def compare_pairs_csv(package, frozen, campaign, choice_campaign, d1_campaign, baseline, out):
    """Rebuild both projections from receipts; audit joins happen only here, after inference."""
    if out.exists():
        raise FileExistsError(out)
    manifest = json.loads((campaign / "manifest.json").read_text())
    hashes = {
        str(p): _sha256(p)
        for p in [campaign / "manifest.json", *sorted((campaign / "records").glob("*.json"))]
    }

    gpt = collect_pairs_csv(
        package, frozen, campaign, executor=None, runtime=manifest["runtime"], offline=True
    )
    hashes[str(campaign / "predictions.csv")] = _sha256(campaign / "predictions.csv")
    rows, selected, inputs = pair_inputs(package)
    hashes.update(inputs)
    hashes[str(frozen)] = _sha256(frozen)
    occurrences, _ = sense_inputs(package)
    controls = {
        r["context_id"]: r
        for r in _read_csv(
            baseline, {"context_id", "spelling_prediction", "category_compatibility"}
        )
    }
    with TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp)
        d1 = compare_d1(package, choice_campaign, d1_campaign, baseline, stage / "d1")
        hashes.update(d1["inputs"])
        result = _read_csv(stage / "d1/comparison.csv", {"context_id"})
        orders = {
            r["pair_id"]: r for r in _read_csv(stage / "d1/order-comparison.csv", {"pair_id"})
        }
        own = defaultdict(list)
        pairs = []
        for r in gpt:
            own[r["occurrence_id"]].append(r["prediction"])
            old = orders[r["pair_id"]]
            pairs.append(
                dict(
                    r,
                    word=old["word"],
                    normal=old["normal"],
                    reverse=old["reverse"],
                    consensus=old["normal"] if old["normal"] == old["reverse"] else "unclear",
                )
            )
        selected_ids = {r["context_id"] for r in selected}
        contextual = defaultdict(list)
        occurrence_rows = []
        for r in occurrences:
            if r["context_id"] not in selected_ids:
                continue
            values = own[r["occurrence_id"]]
            if len(values) != len(r["sense_map"]):
                raise ValueError("Incomplete occurrence candidates")
            label = (
                "compatible"
                if "supported" in values
                else "incompatible"
                if values and all(v == "contradicted" for v in values)
                else "unclear"
            )
            contextual[r["context_id"]].append(label)
            occurrence_rows.append(
                dict(
                    context_id=r["context_id"],
                    occurrence_id=r["occurrence_id"],
                    candidate_count=len(values),
                    luna_sense=label,
                )
            )
        for r in result:
            values = contextual[r["context_id"]]
            label = (
                "incompatible"
                if "incompatible" in values
                else "compatible"
                if values and all(v == "compatible" for v in values)
                else "unclear"
            )
            r["luna_sense"] = label
            control = controls[r["context_id"]]
            r["luna_prediction"] = aggregate_axes(
                dict(
                    spelling=control["spelling_prediction"],
                    pos=control["category_compatibility"],
                    sense=label,
                )
            )

        def summary(group):
            summaries = {}
            for name in ["baseline", "choice", "normal", "reverse", "consensus", "luna"]:
                key = name + "_prediction"
                summaries[name] = dict(
                    metrics=compatibility_metrics([dict(r, prediction=r[key]) for r in group])
                )
                for comparator in ["normal", "choice"]:
                    before = comparator + "_prediction"
                    summaries[name]["versus_" + comparator] = {
                        "eligible_gained": sum(
                            r["reference"] == "compatible"
                            and r[before] != "compatible"
                            and r[key] == "compatible"
                            for r in group
                        ),
                        "eligible_lost": sum(
                            r["reference"] == "compatible"
                            and r[before] == "compatible"
                            and r[key] != "compatible"
                            for r in group
                        ),
                        "rejected_added": sum(
                            r["reference"] == "incompatible"
                            and r[before] != "compatible"
                            and r[key] == "compatible"
                            for r in group
                        ),
                        "rejected_removed": sum(
                            r["reference"] == "incompatible"
                            and r[before] == "compatible"
                            and r[key] != "compatible"
                            for r in group
                        ),
                    }
            return summaries

        def agreements(group):
            return {
                v: dict(
                    agree=sum(r["prediction"] == r[v] for r in group),
                    total=len(group),
                    transitions=dict(Counter(r[v] + "->" + r["prediction"] for r in group)),
                )
                for v in ["normal", "reverse", "consensus"]
            }

        cohorts = {r["context_id"]: r["cohort"] for r in selected}
        report = dict(
            schema="codex-sense-comparison-v1",
            configured_model=manifest["model"],
            reasoning_effort=manifest["effort"],
            reference="existing_assistant_context_audit_not_independent_sense_gold",
            promotion="none",
            sense_id_accuracy=None,
            inputs=hashes,
            pairs=len(pairs),
            selected_contexts=len(result),
            selected_occurrences=len(occurrence_rows),
            automatic_unclear=sum(r["candidate_count"] == 0 for r in occurrence_rows),
            pair_agreement=agreements(pairs),
            labels=dict(Counter(r["prediction"] for r in pairs)),
            pair_agreement_by_cohort={
                c: agreements([r for r in pairs if cohorts[r["context_id"]] == c])
                for c in ["150", "50"]
            },
            cohorts={c: summary([r for r in result if r["cohort"] == c]) for c in ["150", "50"]},
            with_inference={
                c: summary([r for r in result if r["cohort"] == c and int(r["pair_calls"])])
                for c in ["150", "50"]
            },
            without_inference={
                c: summary([r for r in result if r["cohort"] == c and not int(r["pair_calls"])])
                for c in ["150", "50"]
            },
        )
        _check_hashes(hashes)
        dest = stage / "result"
        dest.mkdir()
        for name, data in [
            ("comparison", result),
            ("pairs", pairs),
            ("occurrences", occurrence_rows),
        ]:
            _write_csv(dest / (name + ".csv"), list(data[0]), data)
        _save(dest / "report.json", report)
        dest.rename(out)
    return report
