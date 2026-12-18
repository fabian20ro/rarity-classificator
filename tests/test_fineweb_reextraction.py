import json
from pathlib import Path
import runpy

import pytest

ROOT = Path(__file__).resolve().parents[1] / "docs/research/2026-12-18-fineweb-50"
audit = runpy.run_path(str(ROOT / "audit.py"))


def test_exact_spelling_and_pos_are_separate():
    c = dict(word="gheată", context="o gheată")
    o = dict(
        alignment="unique",
        prediction="noun",
        occurrences_json=json.dumps([dict(start=2, end=8, text="gheată", category="noun")]),
    )
    assert audit["classify"](c, o, "N") == "compatible"
    assert audit["classify"](c, o, "A") == "other_pos"
    with pytest.raises(ValueError, match="spelling"):
        audit["classify"](dict(c, context="o gheață"), o, "N")
    assert audit["classify"](dict(c, context="o gheată și o gheată"), o, "N") == "unaligned"


def test_public_projection_covers_frozen_population():
    rows = audit["read"](ROOT / "results/forms.csv")
    counts = audit["read"](audit["prior"]["HERE"] / "counts.csv")
    report = json.loads((ROOT / "results/report.json").read_text())
    assert len(rows) == len(counts) == 50
    for row, expected in zip(rows, counts, strict=True):
        assert row["word"] == expected["word"]
        assert int(row["extra_exact"]) == int(expected["documents"]) - 2
        assert int(row["extra_exact"]) == sum(
            int(row[k]) for k in ("compatible", "unaligned", "other_pos")
        )
        assert 0 <= int(row["new_hosts"]) <= int(row["compatible_hosts"]) <= int(row["compatible"])
    for name, group in [("all", rows), ("missed", [r for r in rows if r["needed"]])]:
        total = report["totals"][name]
        assert total["forms"] == len(group) == (50 if name == "all" else 11)
        for key in ("new_hosts", "compatible", "compatible_hosts", "extra_exact"):
            assert total[key + "_forms"] == sum(
                int(r[key]) >= (int(r["needed"]) if name == "missed" else 1) for r in group
            )
        assert total["max_two_per_form"] == sum(int(r["capacity"]) for r in group)
        assert total["diverse_forms"] == sum(
            int(r["capacity"]) >= (int(r["needed"]) if name == "missed" else 1) for r in group
        )
