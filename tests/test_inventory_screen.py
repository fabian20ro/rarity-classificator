import pytest
from classificator.evaluation.inventory_screen import screen_csv


def test_counts_once_per_exact_form_and_excludes_reviewed_and_sample(tmp_path):
    inventory = tmp_path / "inventory.csv"
    inventory.write_text(
        "word_id,word,decision_source,baseline_level,type\n1,alb,baseline,4,A\n2,alb,baseline,4,N\n3,om,human,4,N\n4,urs,baseline,4,N\n"
    )
    freq = tmp_path / "freq.csv"
    freq.write_text("word_id,word,document_count\n1,alb,2\n2,alb,2\n3,om,2\n4,urs,2\n")
    pos = tmp_path / "pos.csv"
    pos.write_text("word,document,prediction,alignment\nalb,a,noun,unique\nalb,b,noun,unique\n")
    result = screen_csv(inventory, freq, pos, {"urs"}, {"alb": {"A", "N"}}, {}, set())
    assert [(r["word"], r["action"]) for r in result] == [("alb", "need_score")]


@pytest.mark.parametrize(
    "second,cached,expected",
    [
        ("noun", set(), "need_score"),
        ("noun", {"alb"}, "reuse_score"),
        ("adjective", set(), "no_pair"),
        ("unclear", set(), "no_pair"),
        ("proper_noun", set(), "no_pair"),
    ],
)
def test_same_compatible_category_on_two_documents(tmp_path, second, cached, expected):
    files = fixture(tmp_path, 4, second)
    assert screen_csv(*files, set(), {"alb": {"A", "N"}}, {}, cached)[0]["action"] == expected


def fixture(tmp_path, base, second, doc="b"):
    inv, counts, pos = (tmp_path / name for name in ("inv", "counts", "pos"))
    inv.write_text(f"word_id,word,decision_source,baseline_level,type\n1,alb,baseline,{base},A\n")
    counts.write_text("word_id,word,document_count\n1,alb,2\n")
    pos.write_text(
        f"word,document,prediction,alignment\nalb,a,noun,unique\nalb,{doc},{second},unique\n"
    )
    return inv, counts, pos


@pytest.mark.parametrize(
    "alternatives,expected",
    [((0, 0), "no_alternative"), ((0, 1), "spelling_conflict"), ((1, 0), "spelling_conflict")],
)
def test_frequency_branch_never_requests_score(tmp_path, alternatives, expected):
    files = fixture(tmp_path, 2, "adjective")
    assert (
        screen_csv(*files, set(), {"alb": {"A"}}, {"1": alternatives}, set())[0]["action"]
        == expected
    )


def test_repeated_document_rejected(tmp_path):
    with pytest.raises(ValueError, match="document"):
        screen_csv(*fixture(tmp_path, 4, "noun", "a"), set(), {"alb": {"N"}}, {}, set())


def test_two_feminine_definite_nouns_explain_conflict(tmp_path):
    import csv, json

    inv, counts, pos = fixture(tmp_path, 2, "noun")
    for path in (inv, counts, pos):
        path.write_text(path.read_text().replace("alb", "casa"))
    with inv.open("a") as f:
        f.write("2,casă,human,1,N\n")
    with counts.open("a") as f:
        f.write("2,casă,0\n")
    with pos.open("w") as f:
        writer = csv.writer(f)
        writer.writerow(["word", "document", "prediction", "alignment", "occurrences_json"])
        tokens = [
            dict(
                text="casa",
                category="noun",
                lemma="casă",
                morph=dict(Definite="Def", Gender="Fem", Number="Sing"),
            )
        ]
        for doc in ("a", "b"):
            writer.writerow(["casa", doc, "noun", "unique", json.dumps(tokens)])
    assert (
        screen_csv(inv, counts, pos, set(), {"casa": {"V"}}, {"1": (1, 0)}, set())[0]["action"]
        == "definite_noun"
    )


def test_extra_verified_sense_allows_noun_even_for_inventory_adjective(tmp_path):
    result = screen_csv(
        *fixture(tmp_path, 4, "noun"),
        set(),
        {"alb": {"A"}},
        {},
        set(),
        sense_pos={"alb": {"substantiv neutru"}},
    )
    assert result[0]["action"] == "need_score"


def test_unknown_prediction_cannot_create_spelling_alert(tmp_path):
    with pytest.raises(ValueError, match="observation"):
        screen_csv(*fixture(tmp_path, 2, "typo"), set(), {"alb": {"N"}}, {"1": (1, 0)}, set())
