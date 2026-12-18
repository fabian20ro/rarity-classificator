"""Public pilot replay and paired prompt invariants."""

from pathlib import Path
import runpy

import pytest

HERE = Path(__file__).resolve().parents[1] / "docs/research/2026-12-18-nemotron-diacritics"
experiment = runpy.run_path(str(HERE / "experiment.py"))


def request():
    return dict(
        model=experiment["MODEL"],
        questions={"ro_score": {"instructions": "Text"}},
        state=dict(
            word="ață",
            inventory_type="N",
            form_contract=None,
            evidence=dict(
                valid_pos=["substantiv"],
                coverage="partial",
                senses=[dict(definition="definiție", context=["context"])],
            ),
        ),
    )


def test_crossed_inputs_preserve_spelling_and_pos():
    base = request()
    pos = experiment["variant"](base, "pos")
    spelled = experiment["variant"](base, "spelling_pos")
    assert spelled["state"].pop("litere_exacte") == "a · ț · ă"
    assert spelled["state"] == pos["state"]
    assert pos["state"]["evidence"] == dict(valid_pos=["substantiv"], coverage="partial", senses=[])
    assert base == request()
    assert experiment["variant"](pos, "original") == pos


def test_label_in_sense_rejected():
    q = request()
    q["state"]["evidence"]["senses"][0]["human_level"] = 4
    with pytest.raises(ValueError, match="Unexpected"):
        experiment["variant"](q, "spelling")


def test_identical_distributions_reproduce_pilot_and_reject_false_pairs(tmp_path):
    module = runpy.run_path(str(HERE / "compare.py"))
    controls = module["_indexed"](module["PILOT"] / "probabilities.csv", {"word", "defined"})
    rows = [
        dict(
            word_id=wid,
            word=r["word"],
            **{a + "_" + k: r[k] for a in module["ARMS"] for k in module["P"]},
        )
        for wid, r in controls.items()
    ]
    module["write"](tmp_path / "same.csv", rows)
    module["compare"](tmp_path / "same.csv", tmp_path / "out")
    result = module["_indexed"](tmp_path / "out/predictions.csv", {"word"})
    reference = module["_indexed"](module["PILOT"] / "results/predictions.csv", {"word"})
    assert len(result) == 200
    for wid, r in result.items():
        for arm in module["ARMS"]:
            assert r[arm] == reference[wid]["nemotron"]
            assert r[arm + "_rule"] == reference[wid]["nemotron_rule"]
    changed = next(r for r in rows if controls[r["word_id"]]["defined"] == "0")
    changed["pos_p_L1"] = "0"
    module["write"](tmp_path / "changed.csv", rows)
    with pytest.raises(ValueError, match="reuse"):
        module["compare"](tmp_path / "changed.csv", tmp_path / "invalid")
    assert not (tmp_path / "invalid").exists()
