"""Private archive replacement for the offline inventory demand report."""

from pathlib import Path
import runpy

import pytest


@pytest.fixture
def coverage(monkeypatch, tmp_path):
    folder = Path(__file__).resolve().parents[1] / "docs/research/2026-12-18-nemotron-coverage"
    monkeypatch.syspath_prepend(str(folder))
    module = runpy.run_path(str(folder / "replay.py"))
    env = module["ledger"].__globals__
    monkeypatch.setitem(env, "records", lambda root: {"ata": ("1", 4, 3), "dor": ("7", 4, None)})
    inventory = tmp_path / "candidate.csv"
    inventory.write_text(
        "word_id,word,decision_source\n1,ata,human\n2,as,baseline\n3,as,baseline\n"
        "4,cal,baseline\n5,rar,baseline\n6,nor,baseline\n7,dor,human\n"
    )
    (tmp_path / "forms.csv").write_text("word,loc\nata,N\nas,N\ncal,N\nrar,A\nnor,N\ndor,N\n")
    (tmp_path / "senses.csv").write_text(
        "word,pos,gender_check\nas,N,match\nrar,A,\nnor,N,mismatch\n"
    )
    queue = tmp_path / "queue.csv"
    queue.write_text("word,observed,reason,gender_match\nrar,A,accepted,\n")
    return module, (inventory, tmp_path, queue, tmp_path, {"as": 0.01, "cal": 0.1, "aș": 0.02})


def test_one_pair_per_supported_signalled_form_and_no_human_calls(coverage):
    module, args = coverage
    rows = list(module["ledger"](*args))
    report = module["summarize"](rows)
    assert (report["ids"], report["forms"], report["observed"]) == (7, 6, 1)
    assert (report["first_calls"], report["full_pair_calls"]) == (2, 4)
    assert {r["word"]: r["action"] for r in rows} == {
        "ata": "protected",
        "dor": "protected",
        "as": "missing_both",
        "cal": "no_signal",
        "rar": "missing_both",
        "nor": "needs_senses",
    }
    assert next(r for r in rows if r["word"] == "as")["signal"] == "lexicon_only"
    assert all(r["trigger"] == "" for r in rows if r["word"] != "ata")


def test_queue_pos_drift_is_rejected(coverage):
    module, args = coverage
    args[2].write_text("word,observed,reason,gender_match\nrar,N,accepted,1\n")
    with pytest.raises(ValueError, match="Queue mismatch"):
        list(module["ledger"](*args))
