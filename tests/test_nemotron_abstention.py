from decimal import Decimal
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1] / "docs/research/2026-12-19-nemotron-abstention"
study = runpy.run_path(str(ROOT / "audit.py"))


def test_rejection_abstention_and_wrong_representative_are_distinct():
    p = dict(S1=Decimal(".50"), none_supported=Decimal(".30"), unclear=Decimal(".20"))
    rows = [study["observe"](dict(reference=ref, choice="S1"), p) for ref in ("S2", "noise")]
    for choice in ("none_supported", "unclear"):
        rows.append(
            study["observe"](
                dict(reference="S1", choice=choice),
                {
                    choice: Decimal(".8"),
                    ("unclear" if choice == "none_supported" else "none_supported"): Decimal(".2"),
                },
            )
        )
    result = study["summarize"](rows, "multiple", "all")
    assert result["false_accept"] == result["false_reject"] == result["missed_unclear"] == 1
    assert result["veto_saved"] == result["veto_lost"] == 1
    assert study["auc"](rows[:2], "p_none") == "0.5000"
    assert study["auc"](rows[:1], "p_none") == ""


def test_frozen_replay(tmp_path):
    out = tmp_path / "results"
    study["replay"](out)
    for name in ("contexts.csv", "groups.csv"):
        assert (out / name).read_bytes() == (ROOT / "results" / name).read_bytes()
    rows = study["read"](out / "groups.csv")
    total = rows[0]
    assert [
        int(total[k]) for k in ("n", "supported", "false_accept", "false_reject", "unclear")
    ] == [100, 68, 15, 11, 1]
    for k in ("n", "supported", "false_accept", "false_reject", "strong_false_accept"):
        assert sum(int(r[k]) for r in rows if r["group"].isdigit() and r["kind"] == "all") == int(
            total[k]
        )
