import csv
import hashlib
import json

import pytest

from classificator.evaluation.lexical_index import export_index
from tests.test_local_evidence import heading, meaning, body


def page(html, name="A.json"):
    return ("cache", name, hashlib.sha256(html.encode()).hexdigest(), "masa", html)


def entry(word="masă", text="Mobilă.", tags="regional", ident=1):
    item = meaning(ident, text, tags).replace(
        "</div>", '<span class="badge-source" title="DEX">DEX</span></div>'
    )
    return heading(word, "substantiv feminin") + body(item)


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def test_exact_form_and_restrictions_with_independent_provenance(tmp_path):
    out = tmp_path / "index"
    export_index({"masă": {"N"}, "masa": {"V"}}, [page(entry())], out)
    [s] = read(out / "senses.csv")
    assert (s["word"], s["pos"], s["sense_id"], s["definition"]) == (
        "masă",
        "N",
        "meaning1",
        "Mobilă.",
    )
    assert json.loads(s["tags"]) == ["regional"]
    [p] = read(out / "sources.csv")
    assert (p["query"], p["word"], p["sense_id"], p["file"]) == (
        "masa",
        "masă",
        "meaning1",
        "A.json",
    )
    assert json.loads(p["dictionaries"]) == ["DEX"]


def test_duplicate_witnesses_are_not_duplicate_senses(tmp_path):
    out = tmp_path / "index"
    export_index({"masă": {"N"}}, [page(entry()), page(entry(), "B.json")], out)
    assert len(read(out / "senses.csv")) == 1
    assert len(read(out / "sources.csv")) == 2


@pytest.mark.parametrize("other", [entry(text="Alt sens."), entry(tags="arhaic")])
def test_conflicting_witnesses_are_quarantined(tmp_path, other):
    out = tmp_path / "index"
    export_index({"masă": {"N"}}, [page(entry()), page(other, "B.json")], out)
    assert not read(out / "senses.csv")
    assert len(read(out / "excluded.csv")) == 2


def test_index_rejects_broken_definition_digest_before_publication(tmp_path):
    from classificator.evaluation.lexical_index import index_records, scan_pages

    targets = {"masă": {"N"}}
    [row] = scan_pages(targets, [page(entry())])
    with pytest.raises(ValueError, match="Invalid"):
        index_records(targets, [dict(row, definition="Alterată")], tmp_path / "index")
    assert not (tmp_path / "index").exists()


def test_conflicting_parent_prevents_child_inheriting_unverified_meaning(tmp_path):
    def nested(tag):
        child = meaning(2, "Detaliu.")
        return heading("masă", "substantiv feminin") + body(
            meaning(1, "Mobilă.", tag, child).replace(
                "</div>", '<span class="badge-source" title="DEX">DEX</span></div>'
            )
        )

    out = tmp_path / "index"
    export_index(
        {"masă": {"N"}}, [page(nested("regional")), page(entry(tags="arhaic"), "B.json")], out
    )
    assert not read(out / "senses.csv")
    assert {r["status"] for r in read(out / "excluded.csv")} == {"conflict", "missing_parent"}


def test_observed_pos_is_separate_from_dictionary_coverage(tmp_path):
    out = tmp_path / "index"
    export_index(
        {"masă": {"N", "A"}, "masa": {"V"}},
        [page(entry())],
        out,
        observed={"masă": "A", "masa": "V"},
    )
    forms = {r["word"]: r for r in read(out / "forms.csv")}
    assert forms["masă"]["covered"] == "N"
    assert forms["masă"]["missing"] == "A"
    assert forms["masă"]["status"] == "other_pos"
    assert forms["masa"]["status"] == "no_sense"


def test_no_pos_downgrade_when_observations_missing(tmp_path):
    with pytest.raises(ValueError, match="observation"):
        export_index({"masă": {"N"}}, [page(entry())], tmp_path / "index", observed={})


def test_plural_only_sense_does_not_cover_singular_headword(tmp_path):
    out = tmp_path / "index"
    export_index({"masă": {"N"}}, [page(entry(tags="plural"))], out)
    assert not read(out / "senses.csv")
    [excluded] = read(out / "excluded.csv")
    assert excluded["number"] == "plural"
    assert excluded["status"] == "unaligned"


def test_parent_chain_and_singular_scope_survive_indexing(tmp_path):
    html = heading("masă", "substantiv feminin") + body(
        meaning(1, "Mobilă.", "singular", meaning(2, "Detaliu.")).replace(
            "</div>", '<span class="badge-source" title="DEX">DEX</span></div>'
        )
    )
    out = tmp_path / "index"
    export_index({"masă": {"N"}}, [page(html)], out)
    _, child = read(out / "senses.csv")
    assert (child["parent"], child["context"], child["number"]) == (
        "meaning1",
        "Mobilă. — Detaliu.",
        "singular",
    )


def test_noun_gender_disagreement_visible_without_losing_pos_evidence(tmp_path):
    out = tmp_path / "index"
    export_index(
        {"masă": {"N"}}, [page(entry())], out, observed={"masă": "N"}, raw_pos={"masă": {"M"}}
    )
    [s] = read(out / "senses.csv")
    assert s["gender_check"] == "mismatch"
    [form] = read(out / "forms.csv")
    assert form["status"] == "supported"
    assert form["loc_detail"] == "M"
    assert form["gender_match"] == "0"
