from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1] / "docs/research/2026-12-19-nemotron-risk"
study = runpy.run_path(str(ROOT / "risk.py"))


def test_held_out_labels_do_not_select_their_own_signal():
    rows = [dict(fold=0, group="single", error=1, none=0, unclear=1) for _ in range(2)]
    rows.extend(
        [
            dict(fold=1, group="single", error=1, none=1, unclear=0),
            dict(fold=2, group="single", error=0, none=0.5, unclear=0.5),
        ]
    )
    for error in (1, 0):
        for r in rows[:2]:
            r["error"] = error
        fits = study["crossfit"](rows)
        assert fits[0] == dict(fold=0, group="single", train=2, errors=1, selected="none")
        assert [r["oof"] for r in rows[:2]] == [0, 0]
        assert fits[1]["selected"] == "unclear"


def test_replay_preserves_forms_budgets_and_pair_limits(tmp_path):
    out = tmp_path / "results"
    study["replay"](out)
    for name in ("votes", "fits", "budgets", "pairs"):
        assert (out / f"{name}.csv").read_bytes() == (ROOT / "results" / f"{name}.csv").read_bytes()
    votes = study["read"](out / "votes.csv")
    assert len(votes) == 72
    assert sum(int(r["error"]) for r in votes) == 15
    for word in {r["word"] for r in votes}:
        assert len({r["fold"] for r in votes if r["word"] == word}) == 1
    for r in study["read"](out / "budgets.csv"):
        assert int(r["found"]) + int(r["supported"]) == int(r["budget"])
        assert int(r["strong_false"]) <= 1
    for r in study["read"](out / "pairs.csv"):
        assert len(set(r["words"].split("|"))) == 3
        assert int(r["found"]) + int(r["correct"]) == 3
