import pytest
from tests.test_d1_temperature import read, write
from classificator.evaluation.definite_nouns import compare


def fixture(root):
    forms = root / "forms.csv"
    contexts = root / "contexts.csv"
    nouns = root / "nouns.csv"
    write(forms, [dict(word_id=1, word="gara", cohort="150", delta=0, flag=1, pos_conflicts=2)])
    row = dict(word_id=1, word="gara", context_id="x", conflict=1, lemmas='["gară"]')
    write(contexts, [row, dict(row, context_id="y")])
    write(nouns, [dict(word_id=2, word="gară", type="N")])
    return forms, contexts, nouns


def test_two_consistent_definite_contexts_remove_one_false_alarm(tmp_path):
    rows, report = compare(*fixture(tmp_path))
    assert rows[0]["noun_lemma"] == "gară"
    assert report["150"]["before"]["within_one"] == 1
    assert report["150"]["after"]["within_one"] == 0


@pytest.mark.parametrize("damage", ["missing", "duplicate", "identity", "leak", "conflicts"])
def test_invalid_join_fails(tmp_path, damage):
    f, c, v = fixture(tmp_path)
    rows = read(c)
    if damage == "missing":
        rows.pop()
    elif damage == "duplicate":
        rows[1]["context_id"] = "x"
    elif damage == "identity":
        rows[1]["word"] = "gară"
    elif damage == "conflicts":
        rows[1]["conflict"] = 0
    else:
        write(f, [dict(read(f)[0], cohort="unlabelled")])
    write(c, rows)
    with pytest.raises(ValueError):
        compare(f, c, v)


@pytest.mark.parametrize(
    "lemma,kind", [('["gara"]', "N"), ('["gară","gara"]', "N"), ('["gară"]', "V"), ("[]", "N")]
)
def test_unresolved_keeps_flag_without_inventing_labels(tmp_path, lemma, kind):
    f, c, v = fixture(tmp_path)
    write(f, [dict(read(f)[0], cohort="unlabelled", delta="")])
    data = read(c)
    data[1]["lemmas"] = lemma
    write(c, data)
    write(v, [dict(read(v)[0], type=kind)])
    rows, report = compare(f, c, v)
    assert rows[0]["status"] == "unresolved"
    assert report["unlabelled"]["after"] == dict(flagged=1)


@pytest.mark.parametrize("change", [{"Definite": "Ind"}, {"Number": "Plur"}, {"Gender": "Masc"}])
def test_mixed_occurrences_cannot_confirm_a_passage(tmp_path, change):
    from classificator.evaluation.definite_nouns import project_contexts
    import json

    token = dict(
        text="gara",
        category="noun",
        lemma="gară",
        morph=dict(Definite="Def", Gender="Fem", Number="Sing"),
    )
    other = dict(token, morph=token["morph"] | change)
    path = tmp_path / "pos.csv"
    row = dict(
        word_id=1,
        word="gara",
        context_id="x",
        category_compatibility="incompatible",
        observed_pos="noun",
        occurrences_json=json.dumps([token]),
    )
    write(path, [row, dict(row, context_id="y", occurrences_json=json.dumps([token, other]))])
    a, b = project_contexts(path, {"1"})
    assert json.loads(a["lemmas"]) == ["gară"]
    assert json.loads(b["lemmas"]) == []


@pytest.mark.parametrize("value", ['{"gară":true}', '"gară"', '[""]'])
def test_invalid_lemma_lists_fail_closed(tmp_path, value):
    f, c, v = fixture(tmp_path)
    data = read(c)
    data[0]["lemmas"] = value
    write(c, data)
    with pytest.raises(ValueError):
        compare(f, c, v)
