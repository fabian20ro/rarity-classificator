import pytest
import json

from tests.test_d1_temperature import read, write
from classificator.evaluation.d1_documents import document_counts


def inputs(root):
    docs, pos = [], []
    for i, (doc, text, category, status) in enumerate(
        [
            ("a", "ață", "noun", "compatible"),
            ("a", "ață", "noun", "compatible"),
            ("b", "ata", "noun", "compatible"),
            ("c", "ață", "verb", "compatible"),
            ("d", "ață", "noun", "incompatible"),
        ]
    ):
        identity = dict(context_id=str(i) * 64, word_id="1", word="ață")
        docs.append(dict(**identity, document_sha256=doc * 64))
        pos.append(
            dict(
                **identity,
                observed_pos=category,
                category_compatibility=status,
                alignment="unique",
                occurrences_json=json.dumps([dict(text=text, category=category)]),
            )
        )
    write(root / "docs.csv", docs)
    write(root / "pos.csv", pos)
    return root / "docs.csv", root / "pos.csv"


def test_confirmation_requires_distinct_documents_same_form_and_pos(tmp_path):
    docs, pos = inputs(tmp_path)
    assert document_counts(docs, pos) == {"1": ("ață", 1)}
    rows = read(docs)
    rows[1]["document_sha256"] = "f" * 64
    write(docs, rows)
    assert document_counts(docs, pos) == {"1": ("ață", 2)}


@pytest.mark.parametrize("damage", ["duplicate", "missing", "word", "digest"])
def test_corrupt_document_join_is_not_abstention(tmp_path, damage):
    docs, pos = inputs(tmp_path)
    rows = read(docs)
    if damage == "duplicate":
        rows.append(rows[0])
    elif damage == "missing":
        rows.pop()
    elif damage == "word":
        rows[0]["word"] = "ata"
    else:
        rows[0]["document_sha256"] = ""
    write(docs, rows)
    with pytest.raises(ValueError):
        document_counts(docs, pos)


def test_only_confirmed_downsteps_survive_regardless_of_labels(tmp_path):
    from classificator.evaluation.d1_documents import compare_documents

    docs, pos = inputs(tmp_path)
    source = tmp_path / "predictions.csv"
    row = dict(
        word_id="1",
        word="ață",
        cohort="150",
        wordfreq="",
        human_level="2",
        baseline="4",
        distribution="3",
    )
    other = dict(row, word_id="2", word="ata", cohort="50", human_level="5")
    for label, base, proposal, expected in [
        ("2", "4", "3", 3),
        ("5", "4", "3", 3),
        ("2", "3", "2", 3),
        ("1", "4", "4", 4),
    ]:
        write(source, [dict(row, human_level=label, baseline=base, distribution=proposal), other])
        rows, report = compare_documents(source, docs, pos)
        assert rows[0]["one_document"] == expected
        assert rows[0]["confirmed"] == int(base)
        assert rows[1]["confirmed"] == 4
        assert report["50"]["confirmed"]["all"]["severe"] == 0
        assert report["50"]["signal"]["all"]["severe"] == 1


def test_documents_alone_control_is_independent_of_d1(tmp_path):
    from classificator.evaluation.d1_documents import compare_documents

    docs, pos = inputs(tmp_path)
    rows = read(docs)
    rows[1]["document_sha256"] = "f" * 64
    write(docs, rows)
    source = tmp_path / "predictions.csv"
    write(
        source,
        [
            dict(
                word_id="1",
                word="ață",
                cohort="150",
                wordfreq="",
                human_level="4",
                baseline="4",
                distribution="4",
            )
        ],
    )
    predictions, _ = compare_documents(source, docs, pos)
    assert predictions[0]["documents_only"] == 3
    assert predictions[0]["confirmed"] == 4
