from fractions import Fraction
from pathlib import Path
import runpy

DOC = Path(__file__).resolve().parents[1] / "docs/research"
BASE = DOC / "2026-12-19-nemotron-risk"
ROOT = DOC / "2026-12-19-nemotron-percentiles"
study = runpy.run_path(str(BASE / "risk.py"))


def test_percentiles_use_only_training_group_and_current_fitted_signal():
    rows = []
    for fold in range(5):
        for group in ("single", "multiple"):
            for error in (0, 1):
                none = error if group == "single" else 10
                rows.append(
                    dict(
                        group=group,
                        fold=fold,
                        error=error,
                        none=none,
                        unclear=1 - error,
                        winner=none,
                        sum=1,
                        fixed=none,
                    )
                )
    rows[0]["none"] = 0.5
    rows[1]["none"] = 0.25
    study["crossfit"](rows, percentiles=True)
    assert rows[0]["pct_oof"] == rows[1]["pct_oof"] == Fraction(1, 2)
    assert rows[0]["pct_none"] == Fraction(1, 2)
    assert rows[0]["pct_winner"] == Fraction(1, 4)
    assert rows[2]["pct_none"] == Fraction(1, 2)


def test_replay_preserves_all_raw_controls_and_frozen_pair_populations(tmp_path):
    out = tmp_path / "results"
    study["replay"](out, percentiles=True)
    for name in ("votes", "fits", "budgets", "pairs"):
        file = name + ".csv"
        assert (out / file).read_bytes() == (ROOT / "results" / file).read_bytes()
        original = study["read"](BASE / "results" / file)
        projected = [
            {k: r[k] for k in original[0]}
            for r in study["read"](out / file)
            if not r.get("method", "").startswith("pct_")
        ]
        assert projected == original
