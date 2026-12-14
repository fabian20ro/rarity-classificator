"""Offline diagnostic only. Keep the baseline on abstention."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from . import d1_reporting as reporting
from .d1_calibration import evaluate_d1_calibration
from .d1_publication import _rename_exclusive
from .dataset import _write_csv, _sha256
from .judge_comparison import _indexed


def _step(baseline, target):
    return int(target >= baseline + 2) - int(target <= baseline - 2)


def distribution_step(row):
    baseline = int(row["baseline"])
    gap = _step(baseline, int(row["d1_calibrated"]))
    margin = sum(float(row[f"p_L{i}"]) for i in (4, 5)) - sum(float(row[f"p_L{i}"]) for i in (1, 2))
    direction = gap if gap * margin >= 0.10 else 0
    return gap, margin, direction


def _predict(row, evidence):
    baseline = int(row["baseline"])
    gap, margin, direction = distribution_step(row)
    lexical = 0
    if int(evidence["literal_unmarked"]) >= 2:
        lexical = _step(baseline, 1)
    elif int(evidence["restricted_only"]):
        lexical = _step(baseline, 5)
    return dict(
        row,
        **evidence,
        margin=margin,
        disagreement=baseline + gap,
        distribution=baseline + direction,
        lexical=baseline + lexical,
        selective=baseline + (direction if direction == lexical else 0),
    )


def evaluate_selective(inputs, references, evidence, output):
    inputs, evidence, output = map(Path, (inputs, evidence, output))
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    digest = _sha256(evidence)
    signals = _indexed(evidence, {"word", "literal_unmarked", "restricted_only"})
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "output"
        stage.mkdir()
        control = stage / "calibration"
        evaluate_d1_calibration(inputs, references, control)
        saved = _indexed(control / "predictions.csv", {"word"})
        if saved.keys() != signals.keys() or any(
            saved[k]["word"] != r["word"] for k, r in signals.items()
        ):
            raise ValueError("Lexical identity mismatch")
        for r in signals.values():
            if (
                set(r) != {"word_id", "word", "literal_unmarked", "restricted_only"}
                or not r["literal_unmarked"].isascii()
                or not r["literal_unmarked"].isdigit()
                or r["restricted_only"] not in {"0", "1"}
                or (int(r["restricted_only"]) and int(r["literal_unmarked"]))
            ):
                raise ValueError("Invalid lexical signals")
        rows = [_predict(r, signals[k]) for k, r in saved.items()]
        _write_csv(stage / "predictions.csv", list(rows[0]), rows)
        methods = ["disagreement", "distribution", "lexical", "selective"]
        report = dict(
            automatic_promotion=False, evidence_sha256=digest, cohorts={}, changes={}, paired={}
        )
        for cohort in ("150", "50"):
            group = [r for r in rows if r["cohort"] == cohort]
            subsets = reporting.subsets(group)
            report["cohorts"][cohort] = reporting.metrics(
                subsets, ["baseline", "d1_calibrated", *methods]
            )
            report["changes"][cohort] = {
                m: sum(r[m] != int(r["baseline"]) for r in group) for m in methods
            }
            report["paired"][cohort] = {
                m: reporting.paired(subsets, m, "baseline") for m in methods
            }
        report["decisions"] = {
            m: reporting.gate(report["cohorts"], "selective", m) for m in ("baseline", "lexical")
        }
        (stage / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
        if _sha256(evidence) != digest:
            raise ValueError("Lexical inputs changed")
        _rename_exclusive(stage, output)
        return report


def extract_signals(path, items):
    """Only explicit labels count. Missing metadata is not evidence of common usage."""
    from .lexical_evidence import read_lexical_evidence, missing_definition_pos

    evidence = read_lexical_evidence(path, items)
    rows = []
    for item in items:
        value = evidence[item.word_id]
        senses = value["senses"]
        literal = {
            s["definition"].strip().casefold()
            for s in senses
            if s.get("form_relation", {}).get("relation") == "literal_heading"
            and s.get("usage_labels") == []
            and not s["number_restriction"]
        }
        restricted = (
            bool(senses)
            and not missing_definition_pos(value)
            and all(
                any(
                    set(label.casefold().split()) & {"regional", "învechit", "rar"}
                    for label in s.get("usage_labels", [])
                )
                for s in senses
            )
        )
        rows.append(
            dict(
                word_id=item.word_id,
                word=item.word,
                literal_unmarked=len(literal),
                restricted_only=int(restricted),
            )
        )
    return rows
