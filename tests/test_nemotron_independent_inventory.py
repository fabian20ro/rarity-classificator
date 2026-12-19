from collections import Counter
from pathlib import Path
import runpy

import pytest

ROOT = Path(__file__).resolve().parents[1] / "docs/research/2026-12-19-independent-contexts"
study = runpy.run_path(str(ROOT / "inventory.py"))


def test_replay_preserves_exclusions_and_document_groups(tmp_path):
    out = tmp_path / "results"
    study["replay"](out)
    for name in ("inventory.csv", "coverage.csv"):
        assert (out / name).read_bytes() == (ROOT / "results" / name).read_bytes()
    rows = study["read"](out / "inventory.csv")
    assert len({r["context_id"] for r in rows}) == 321
    proxy = [r for r in rows if r["status"] == "proxy"]
    assert Counter(r["decision"] for r in proxy) == {"eligible": 126, "rejected": 30}
    assert len({r["doc_group"] for r in proxy}) == 133
    assert not {r["doc_group"] for r in proxy} & {r["doc_group"] for r in rows if r["pool"] == "1"}
    assert all(r["sense-100"] == r["extra-81"] == "0" and int(r["candidates"]) > 0 for r in proxy)
    assert sum(n == 2 for n in Counter(r["word"] for r in proxy).values()) == 60


def test_changed_projection_fails_before_publication(tmp_path, monkeypatch):
    (tmp_path / "overlap.csv").write_text("context_id\n")
    (tmp_path / "overlap.sha256").write_bytes((ROOT / "overlap.sha256").read_bytes())
    monkeypatch.setitem(study["replay"].__globals__, "HERE", tmp_path)
    with pytest.raises(ValueError, match="Changed input"):
        study["replay"](tmp_path / "results")
    assert not (tmp_path / "results").exists()
