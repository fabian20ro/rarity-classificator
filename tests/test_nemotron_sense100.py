import json
from pathlib import Path
import runpy

import pytest

ROOT = Path(__file__).resolve().parents[1] / "docs/research/2026-12-18-nemotron-sense-100"
prepare = runpy.run_path(str(ROOT / "run.py"))
compare = runpy.run_path(str(ROOT / "compare.py"))


def test_only_span_and_morphology_cross_the_observation_boundary():
    hit = dict(start=2, end=5, pos="NOUN", morph={}, audit="secret", human_level=5)
    q = prepare["payload"]("ata", "o ata", hit, [dict(definition="sens")])
    assert set(q["state"]) == {"word", "context", "occurrence", "observed_analysis", "candidates"}
    assert "secret" not in json.dumps(q)
    assert q["state"]["observed_analysis"] == dict(pos="NOUN", morph={})
    assert set(q["questions"]["compatibility"]["criteria"]) == {"S1", "unclear", "none_supported"}


def test_diacritic_substitution_is_not_exact():
    with pytest.raises(ValueError, match="span"):
        prepare["payload"]("ata", "ață", dict(start=0, end=3), [{}])


def test_selecting_an_alternative_is_distinct_from_rejecting_support():
    rows = [
        dict(reference="S1", choice="S2"),
        dict(reference="gap", choice="unclear"),
        dict(reference="name", choice="S1"),
        dict(reference="S1", choice="none_supported"),
    ]
    assert compare["metrics"](rows) == dict(
        n=4, supported=2, exact=0, accepted=1, false_accept=1, rejected=1, unclear=1
    )


@pytest.mark.parametrize(
    "a,b,status",
    [
        ("S1", "S2", "different"),
        ("S1", "S1", "same"),
        ("S1", "unclear", "one"),
        ("unclear", "none_supported", "none"),
    ],
)
def test_pair_status(a, b, status):
    assert compare["pair"](a, b) == status


def test_public_replay_without_private_text(tmp_path):
    out = tmp_path / "replay"
    compare["compare"](ROOT / "predictions.csv", out)
    for name in ("contexts.csv", "pairs.csv", "report.json"):
        assert (out / name).read_bytes() == (ROOT / "results" / name).read_bytes()
