"""Offline lexical projection for the private Nemotron queue."""

from pathlib import Path
import runpy

import pytest

prepare = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "docs/research/2026-12-18-nemotron-strict/prepare.py")
)
project = prepare["project"]


def test_child_explicit_number_replaces_inherited_number():
    parent = dict(
        word="graminee",
        pos="N",
        gender_check="match",
        sense_id="1",
        parent="",
        tags='["(la) plural"]',
        number="plural",
        definition="familie",
        detail="substantiv feminin",
    )
    child = dict(
        parent,
        sense_id="2",
        parent="1",
        tags='["(la) plural","(la) singular","regional"]',
        number="singular",
        definition="plantă",
    )
    item, reason = project(child, {("graminee", "N", "1"): parent}, {"F"})
    assert not reason
    assert item["context"] == ["familie"]
    assert item["grammar"] == ["singular"]
    assert item["usage_labels"] == ["(la) singular", "regional"]
    assert project(parent, {}, {"F"})[0]["grammar"] == ["plural"]


@pytest.mark.parametrize(
    "tags,excluded",
    [('["intranzitiv"]', "transitivity"), ('["tranzitiv intranzitiv"]', ""), ('["reflexiv"]', "")],
)
def test_transitive_loc_only_excludes_explicit_intransitive_only(tags, excluded):
    row = dict(
        word="test",
        pos="V",
        sense_id="1",
        parent="",
        tags=tags,
        number="",
        definition="sens",
        detail="verb",
    )
    assert project(row, {}, {"VT"})[1] == excluded
    assert project(row, {}, {"V"})[1] == ""


def test_unknown_noun_gender_excluded():
    assert project(dict(word="test", pos="N", sense_id="1", gender_check="unknown"), {}, {"M"}) == (
        None,
        "gender",
    )
