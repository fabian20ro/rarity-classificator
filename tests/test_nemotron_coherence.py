from pathlib import Path
import runpy

import pytest

ROOT = Path(__file__).resolve().parents[1] / "docs/research/2026-12-20-nemotron-coherence"
study = runpy.run_path(str(ROOT / "coherence.py"))
prep = runpy.run_path(str(ROOT / "prepare.py"))


def test_text_indicators_and_clipped_edges():
    signals = study["signals"]
    assert signals("Cuvinte scrise bine. Cuvinte scrise corect.") == dict(
        repeat=1, disconnect=0, fragment=0
    )
    assert signals("Copiii citesc cărțile. Trenul pleacă mâine.")["disconnect"]
    assert signals("Capăt. una. alta. capăt")["fragment"]
    assert not signals("Capăt. una. capăt")["fragment"]


def test_replay_preserves_both_denominators(tmp_path):
    out = tmp_path / "results.csv"
    study["replay"](out)
    assert out.read_bytes() == (ROOT / "results.csv").read_bytes()
    for r in study["read"](out):
        if r["sample"] == "all":
            assert int(r["false_removed"]) + int(r["false_left"]) == (
                7 if r["threshold"] == "90" else 17
            )
            assert int(r["correct_lost"]) + int(r["correct_left"]) == (
                62 if r["threshold"] == "90" else 121
            )


def test_inventory_protects_all_ids_and_reuses_only_exact_requests():
    forms = [dict(word="test", word_ids="2|1", action="no_signal")]
    lex = [dict(word="test", loc_detail="N|A")]
    ids = [
        dict(word="test", word_id=i, decision_source="baseline", type=t, final_level="5")
        for i, t in [("2", "A"), ("1", "N")]
    ]

    def run(prior):
        return list(prep["plan"](forms, lex, ids, prior, dict(ro_score={})))[0]

    status, q, _ = run([])
    assert status == "pending"
    assert q["state"] == dict(
        word="test",
        inventory_type="N",
        form_contract=None,
        evidence=dict(
            coverage="source_bounded_not_exhaustive",
            senses=[],
            valid_pos=["adjectiv", "substantiv neutru"],
        ),
    )
    cache = [
        dict(
            word="test", word_ids="1|2", control_request=prep["digest"](q), control_record="record"
        )
    ]
    assert run(cache) == ("cached", q, "record")
    lex[0]["loc_detail"] = "A"
    assert run(cache)[0] == "pending"
    lex[0]["loc_detail"] = "T|VT"
    assert run(cache) == ("hold_pos", None, "")
    ids[0]["decision_source"] = "human"
    assert run(cache) == ("protected", None, "")
    forms[0]["word_ids"] = "1"
    with pytest.raises(ValueError, match="membership"):
        run(cache)
