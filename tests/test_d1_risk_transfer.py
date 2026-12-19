from decimal import Decimal
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1] / "docs/research/2026-12-19-d1-risk-transfer"
study = runpy.run_path(str(ROOT / "transfer.py"))


def test_cutoff_bounds_allow_only_tied_items_to_move():
    rows = [
        dict(word=str(i), slot=str(i), doc_group=i, winner=Decimal(x), error=e)
        for i, (x, e) in enumerate([(".7", 1), (".6", 0), (".6", 1), (".6", 1), (".1", 0)])
    ]
    result = study["budget"](rows, "winner", 3)
    assert (result["minimum"], result["found"], result["maximum"]) == (2, 2, 3)
    assert result["tie"] == 1


def test_replay_preserves_both_nested_queues_and_counts():
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "results"
        study["replay"](out)
        for name in ("contexts", "coverage", "budgets"):
            assert (out / f"{name}.csv").read_bytes() == (
                ROOT / "results" / f"{name}.csv"
            ).read_bytes()
        rows = study["read"](out / "contexts.csv")
        assert len({r["slot"] for r in rows}) == 156
        assert sum(r["shared_host"] == "0" for r in rows) == 120
        assert all(bool(r["winner"]) == r["choice"].startswith("S") for r in rows)
        results = study["read"](out / "budgets.csv")
        assert len(results) == 72
        for row in results:
            assert int(row["minimum"]) <= int(row["found"]) <= int(row["maximum"])
            assert int(row["found"]) + int(row["supported"]) == int(row["budget"])
