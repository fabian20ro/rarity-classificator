from decimal import Decimal
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1] / "docs/research/2026-12-19-nemotron-strong-errors"
audit = runpy.run_path(str(ROOT / "audit.py"))


def test_replay_strong_votes_and_linked_errors(tmp_path):
    out = tmp_path / "results"
    audit["replay"](out)
    for name in ("votes.csv", "errors.csv"):
        assert (out / name).read_bytes() == (ROOT / "results" / name).read_bytes()
    votes = audit["read"](out / "votes.csv")
    errors = audit["read"](out / "errors.csv")
    assert len({r["slot"] for r in votes}) == len(votes) == 69
    assert all(
        Decimal(r["probability"]) >= Decimal(".90") and r["token"] == r["word"] for r in votes
    )
    assert errors == [r for r in votes if r["decision"] == "rejected"]
    assert len(errors) == 7
    assert sum(r["shared_host"] == "0" for r in errors) == 6
    assert all(
        r["status"] == "candidate" and r["number_status"] == "not_restricted" for r in errors
    )
    assert sum(r["status"] == "excluded" for r in votes) == 3
    injury = [r for r in errors if r["word"] == "rănire"]
    assert len({r["context_sha256"] for r in injury}) == 2
    assert len({r["sense_sha256"] for r in injury}) == 1
