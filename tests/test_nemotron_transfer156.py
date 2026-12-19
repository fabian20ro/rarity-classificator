import json
from pathlib import Path
import runpy

import pytest

ROOT = Path(__file__).resolve().parents[1] / "docs/research/2026-12-19-nemotron-transfer-156"
study = runpy.run_path(str(ROOT / "compare.py"))


def test_projection_checks_candidate_set_ties_and_identity():
    targets = {"a": dict(word="test", candidates="1")}
    p = json.dumps(dict(S1=0.5, none_supported=0.5, unclear=0))
    r = dict(word="test", context_id="a", choice="unclear", request="q", probabilities=p)
    assert study["validate"]([r], targets)[0]["choice"] == "unclear"
    for bad in (
        [dict(r, choice="S1")],
        [dict(r, context_id="b")],
        [r, r],
        [dict(r, probabilities='{"S1":1}')],
    ):
        with pytest.raises(ValueError):
            study["validate"](bad, targets)


def test_paired_replay_covers_the_frozen_ids_and_both_cohorts(tmp_path):
    out = tmp_path / "results"
    study["replay"](out)
    for name in ("contexts", "coverage", "budgets", "paired"):
        assert (out / f"{name}.csv").read_bytes() == (ROOT / "results" / f"{name}.csv").read_bytes()
    rows = study["read"](out / "contexts.csv")
    assert len(rows) == 156
    assert {r["slot"] for r in rows} == set((ROOT / "ids.txt").read_text().splitlines())
    for name, n in (("all", 156), ("new_host", 120)):
        data = [r for r in rows if name == "all" or r["shared_host"] == "0"]
        assert len(data) == n
        for r in data:
            gold = r["decision"] == "eligible"
            correct = r["choice"].startswith("S") == gold
            old = r["d1_choice"].startswith("S") == gold
            assert (r["change"] in ("improved", "both_correct")) == correct
            assert (r["change"] in ("worse", "both_correct")) == old
