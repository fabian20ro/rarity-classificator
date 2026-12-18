from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1] / "docs/research/2026-12-18-nemotron-context-quality"
study = runpy.run_path(str(ROOT / "quality.py"))


def test_either_document_can_trigger_abstention():
    clean = dict(flags="", enough="1")
    short = dict(flags="", enough="0")
    damaged = dict(flags="markup", enough="1")
    for pair in ([clean, short], [short, clean]):
        assert study["passes"](pair, "surface")
        assert not study["passes"](pair, "strict")
    assert not study["passes"]([clean, damaged], "surface")
    assert study["passes"]([damaged, short], "none")


def test_replay_preserves_decisions_but_attributes_quality_first(tmp_path):
    out = tmp_path / "results"
    study["replay"](out)
    for name in ("comparison.csv", "ledger.csv"):
        assert (out / name).read_bytes() == (ROOT / "results" / name).read_bytes()
    rows = study["read"](out / "ledger.csv")
    assert len(rows) == 23
    assert {r["word"] for r in rows if r["strict_90"] == "quality"} == {"petardă", "gulaș"}
    for row in rows:
        assert (
            (row["strict_90"] == "keep")
            == (row["surface_90"] == "keep")
            == (row["none_90"] == "keep")
        )
