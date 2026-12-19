import json
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1] / "docs/research/2026-12-18-nemotron-extra-81"
compare = runpy.run_path(str(ROOT / "compare.py"))
runner = runpy.run_path(str(ROOT / "run.py"))


def test_select_complete_pair_even_if_first_candidate_blocks_both():
    def item(host, text):
        c = dict(url="https://" + host, context="pom " + text, word="pom")
        o = dict(
            alignment="unique",
            prediction="noun",
            occurrences_json=json.dumps([dict(start=0, end=3, text="pom", category="noun")]),
        )
        return c, o

    items = [
        item("a", "1"),
        item("b", "2"),
        item("a", "3"),
        item("c", "2"),
        item("c", "3"),
        item("c", "4"),
        item("d", "3"),
    ]
    assert runner["select"](items, "N") == items[-2:]


def test_quorum_requires_same_candidate_and_bridge_requires_original_vote():
    def vote(label, p=0.90):
        return dict(choice=label, probabilities=json.dumps({label: p}))

    decide = compare["decide"]
    a, b = vote("S1"), vote("S2")
    none = [vote("unclear"), vote("none_supported")]
    assert decide(none, [a, a]) == dict(base=set(), expanded={"S1"}, bridge=set())
    assert decide([a, vote("S1", 0.899)], [a, b]) == dict(
        base=set(), expanded={"S1"}, bridge={"S1"}
    )
    assert decide([a, a], [b, b]) == dict(base={"S1"}, expanded={"S1", "S2"}, bridge={"S1"})


def test_frozen_comparison(tmp_path):
    out = tmp_path / "results"
    compare["compare"](ROOT / "predictions.csv", out)
    for name in ("forms.csv", "report.json"):
        assert (out / name).read_bytes() == (ROOT / "results" / name).read_bytes()
    report = json.loads((out / "report.json").read_text())
    assert (report["base"]["correct"], report["base"]["false"]) == (10, 1)
    for x in report.values():
        assert x["correct"] == 10 + len(x["recovered"])
        assert x["false"] == 1 + len(x["introduced"])
