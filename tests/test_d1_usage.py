import json
from unittest.mock import Mock

from classificator.evaluation.d1_usage import collect_d1_usage_csv
from classificator.evaluation.usage_evidence import build_usage_evidence
from tests.test_usage_evidence import setup, add_contexts, read
from tests.test_exact_form import write_csv
from tests.test_d1_scorer import models, response
from tests.test_d1_score_mode import QUESTION, native


def fixture(root):
    args = setup(root)
    add_contexts(
        args,
        [
            dict(
                word="ață",
                url="https://example.ro/a",
                year="2021",
                sha256="a" * 64,
                context="Fir de ață albă.",
            )
        ],
        [("eligible", "Fir pentru cusut.")],
    )
    pack = root / "pack"
    build_usage_evidence(*args, pack)
    vocab = root / "vocabulary.csv"
    write_csv(vocab, [dict(word_id=1, word="ata", type="N"), dict(word_id=2, word="ață", type="N")])
    return vocab, pack


def session():
    http = Mock()
    http.get.return_value = response(models())
    http.post.return_value = response(native())
    return http


def test_three_arms_add_only_usage_then_eligible_context_without_scores(tmp_path):
    vocab, pack = fixture(tmp_path)
    states = {}
    for arm in "ABC":
        http = session()
        collect_d1_usage_csv(
            vocab, pack, tmp_path / arm, arm=arm, model="d1-3b", question=QUESTION, http=http
        )
        states[arm] = [
            json.loads((tmp_path / arm / "records" / f"{i}.json").read_text())["request"]["state"][
                "evidence"
            ]
            for i in [1, 2]
        ]
        assert [r["rarity_level"] for r in read(tmp_path / arm / "predictions.csv")] == ["3", "3"]
    assert states["A"][0]["valid_pos"] == ["substantiv feminin"]
    assert "usage" not in states["A"][0]
    assert states["B"][0]["usage"]["wordfreq"] == dict(frequency=None, status="censored")
    assert states["B"][0] == states["C"][0]
    assert states["C"][1]["usage"]["contexts"] == [
        dict(text="Fir de ață albă.", observed_pos="substantiv feminin", crawl_year=2021)
    ]
    for i in [0, 1]:
        assert {k: v for k, v in states["B"][i].items() if k != "usage"} == states["A"][i]
        assert "human_level" not in json.dumps(states["C"][i])


import hashlib
import pytest


@pytest.mark.parametrize(
    "defect",
    [
        "hash",
        "identity",
        "label",
        "lexical_label",
        "frequency",
        "boolean",
        "duplicate",
        "context",
        "missing",
    ],
)
def test_invalid_pack_fails_before_model_access(tmp_path, defect):
    vocab, pack = fixture(tmp_path)
    path = pack / "prompt-evidence.jsonl"
    packets = [json.loads(s) for s in path.read_text().splitlines()]
    if defect == "identity":
        packets[0]["word"] = "ață"
    if defect == "label":
        packets[0]["human_level"] = 5
    if defect == "lexical_label":
        packets[0]["lexical"]["predicted_level"] = 2
    if defect == "frequency":
        packets[0]["fineweb"]["frequency"] = -1
    if defect == "boolean":
        packets[0]["fineweb"]["count"] = False
    if defect == "duplicate":
        packets.append(packets[0])
    if defect == "context":
        packets[0]["contexts"] = packets[1]["contexts"]
    if defect == "missing":
        packets.pop()
    path.write_text("".join(json.dumps(p) + "\n" for p in packets))
    if defect != "hash":
        m = json.loads((pack / "manifest.json").read_text())
        m["artifacts"][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        (pack / "manifest.json").write_text(json.dumps(m))
    http = session()
    with pytest.raises(ValueError):
        collect_d1_usage_csv(
            vocab, pack, tmp_path / "out", arm="C", model="d1-3b", question=QUESTION, http=http
        )
    http.get.assert_not_called()
    http.post.assert_not_called()


def test_failure_blocks_resume_and_successful_replay_never_repeats_requests(tmp_path):
    vocab, pack = fixture(tmp_path)
    http = session()
    http.post.side_effect = [response({})]
    kw = dict(arm="C", model="d1-3b", question=QUESTION, http=http)
    with pytest.raises(RuntimeError, match="failed"):
        collect_d1_usage_csv(vocab, pack, tmp_path / "out", **kw)
    assert http.post.call_count == 1
    http.reset_mock()
    http.post.side_effect = None
    with pytest.raises(RuntimeError, match="failed"):
        collect_d1_usage_csv(vocab, pack, tmp_path / "out", **kw)
    http.post.assert_not_called()
    collect_d1_usage_csv(vocab, pack, tmp_path / "out", retry_failed=True, **kw)
    assert http.post.call_count == 2
    collect_d1_usage_csv(vocab, pack, tmp_path / "out", **kw)
    assert http.post.call_count == 2
    with pytest.raises(ValueError, match="changed"):
        collect_d1_usage_csv(vocab, pack, tmp_path / "out", **dict(kw, arm="B"))


def test_moved_usage_tree_rebinds_local_sources_and_detects_tampering(tmp_path):
    import shutil
    import pytest
    from classificator.evaluation.d1_usage import usage_inputs
    from tests.test_d1_compatibility import native as choice
    from classificator.evaluation.d1_compatibility import (
        compatibility_inputs,
        collect_compatibility_csv,
    )

    source = tmp_path / "source"
    source.mkdir()
    vocab, pack = fixture(source)
    expected = compatibility_inputs(vocab, pack)
    moved = tmp_path / "moved"
    shutil.copytree(source, moved)
    new_vocab, new_pack = moved / vocab.name, moved / pack.name
    assert str(source) not in (new_pack / "manifest.json").read_text()
    assert str(source) not in (new_pack / "source-provenance.json").read_text()
    (source / "inputs/lexical.csv").unlink()
    assert compatibility_inputs(new_vocab, new_pack) == expected
    http = session()
    http.post.return_value = response(choice())
    collect_compatibility_csv(new_vocab, new_pack, moved / "campaign", model="d1-3b", http=http)
    (moved / "inputs/lexical.csv").write_text("changed")
    with pytest.raises(ValueError, match="source"):
        usage_inputs(new_vocab, new_pack, "C")
