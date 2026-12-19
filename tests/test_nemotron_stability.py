from collections import Counter
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1] / "docs/research/2026-12-19-nemotron-stability"
study = runpy.run_path(str(ROOT / "repeat.py"))


def test_partition_is_balanced_and_independent_of_input_order():
    words = [str(n) for n in range(50)]
    for seed in range(1, 101):
        folds = study["partition"](words, seed)
        assert folds == study["partition"](reversed(words), seed)
        assert Counter(folds.values()) == {n: 10 for n in range(5)}


def test_only_mixed_ties_crossing_cutoff_change_yield():
    rows = [dict(score=s, error=e) for s, e in [(3, 1), (3, 1), (2, 0), (2, 1)]]
    assert study["boundary"](rows, "score", 1) == (True, False)
    assert study["boundary"](rows, "score", 2) == (False, False)
    assert study["boundary"](rows, "score", 3) == (True, True)


def test_repeat_reproduces_100_splits_and_paired_counts(tmp_path):
    out = tmp_path / "results"
    study["replay"](out)
    for name in ("summary.csv", "runs.csv"):
        assert (out / name).read_bytes() == (ROOT / "results" / name).read_bytes()
    runs = study["read"](out / "runs.csv")
    assert [int(r["seed"]) for r in runs] == list(range(1, 101))
    stats = study["read"](out / "summary.csv")
    assert len(stats) == 60
    for s in stats:
        assert sum(int(s[k]) for k in ("wins", "draws", "losses")) == 100
        assert int(s["sensitive"]) <= int(s["ties"]) <= 100
        key = f"{s['population']}_{s['budget']}_"
        if key + s["method"] in runs[0]:
            assert int(s["wins"]) == sum(
                int(r[key + s["method"]]) > int(r[key + "unclear"]) for r in runs
            )
