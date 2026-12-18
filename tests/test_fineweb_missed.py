from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1] / "docs/research/2026-12-18-fineweb-missed"
study = runpy.run_path(str(ROOT / "availability.py"))


def test_minimum_extra_witnesses_requires_same_positive_choice():
    yes = dict(choice="S1", probabilities='{"S1":0.90}')
    other = dict(choice="S2", probabilities='{"S2":0.99}')
    low = dict(choice="S1", probabilities='{"S1":0.899}')
    no = dict(choice="none_supported", probabilities='{"none_supported":0.98}')
    assert study["needed"]([yes, yes]) == 0
    assert study["needed"]([yes, other]) == 1
    assert study["needed"]([low, no]) == 2


def test_replay_missed_pairs_and_host_constraint(tmp_path):
    out = tmp_path / "missed.csv"
    study["replay"](out)
    assert out.read_bytes() == (ROOT / "missed.csv").read_bytes()
    rows = study["read"](out)
    assert len(rows) == 11
    assert sum(int(r["needed"]) for r in rows) == 17
    assert all(r["enough_docs"] == "1" for r in rows)
    assert [r["word"] for r in rows if r["enough_new_hosts"] == "0"] == ["opina"]
