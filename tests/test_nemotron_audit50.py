from pathlib import Path
import runpy

import pytest

api = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "docs/research/2026-12-18-nemotron-audit-50/audit.py")
)


@pytest.mark.parametrize(
    "a,b,status",
    [("1", "1", "same"), ("1", "2", "different"), ("name", "1", "one"), ("gap", "noise", "none")],
)
def test_pair_requires_a_shared_sense_not_just_two_documents(a, b, status):
    positions = {"1": "sense-A", "2": "sense-B"}
    assert api["classify"](*(api["resolve"](k, positions) for k in (a, b))) == status


@pytest.mark.parametrize("label", ["", "3", "0", "01", "unknown"])
def test_cannot_invent_a_sense_or_a_disposition(label):
    with pytest.raises(ValueError):
        api["resolve"](label, {"1": "sense-A"})
