import json
from pathlib import Path
import runpy

import pytest

api = runpy.run_path(
    str(
        Path(__file__).resolve().parents[1]
        / "docs/research/2026-12-18-nemotron-simulation/simulate.py"
    )
)


def test_only_control_four_changes_defined_three_and_never_a_large_jump():
    for defined in range(1, 6):
        for control in range(1, 6) if defined == 3 else [None]:
            value = api["simulate"](4, defined, control)
            assert value == (4 if (control, defined) == (4, 3) else defined)
            assert (abs(value - 4) >= 2) == (defined <= 2)


@pytest.mark.parametrize("case", [(3, 3, 4), (4, 3, None), (4, 1, 4), (4, 3, 0), (4, 6, None)])
def test_wrong_population_or_missing_or_extra_control_is_rejected(case):
    with pytest.raises(ValueError):
        api["simulate"](*case)


def snippet(doc, word="ata"):
    hit = dict(text=word, start=0, end=3, category="noun", lemma=word)
    return (
        dict(
            word="ata",
            document=doc,
            occurrences_json=json.dumps([hit]),
            prediction="noun",
            alignment="unique",
        ),
        dict(
            word="ata",
            sha256=doc,
            url="https://example.org/" + doc,
            context=word + " este exemplul ales.",
        ),
    )


def test_distinct_documents_can_still_share_a_host():
    result = api["documents"]([snippet("a"), snippet("b")], "ata", "N")
    assert result["two_hosts"] == 0 and result["lemma_docs"] == 2


@pytest.mark.parametrize("other", [snippet("a"), snippet("b", "ață")])
def test_repeated_document_or_different_spelling_rejected(other):
    with pytest.raises(ValueError):
        api["documents"]([snippet("a"), other], "ata", "N")


def test_only_senses_for_observed_pos_count_for_usage_markers():
    senses = [
        dict(usage_labels=["învechit popular"], number_restriction=""),
        dict(usage_labels=[], number_restriction=""),
    ]
    links = [dict(pos=p, sources='["source"]', position=i) for i, p in enumerate(["N", "A"], 1)]
    assert api["lexical"](senses, links, "N")["marked_only"] == 1
    assert api["lexical"](senses, links, "A")["marked_only"] == 0
