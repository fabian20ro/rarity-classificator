"""Contract tests through the public CSV collectors. All transports are local doubles."""

import json
from functools import partial

import pytest

from classificator.evaluation.d1_compatibility import collect_compatibility_csv
from classificator.evaluation.d1_sense import collect_sense_csv
from classificator.evaluation.d1_sense_pairs import collect_pairs_csv
from tests.test_d1_compatibility import native as compatibility_answer
from tests.test_d1_scorer import response
from tests.test_d1_sense import native, pack
from tests.test_d1_usage import fixture, session


@pytest.fixture(params=["context", "sense", "pair"])
def campaign(tmp_path, request):
    http = session()
    out = tmp_path / "out"
    if request.param == "context":
        vocab, package = fixture(tmp_path)
        collect = partial(collect_compatibility_csv, vocab, package)
        answer = compatibility_answer()
    else:
        package, _ = pack(tmp_path)
        if request.param == "sense":
            collect = partial(collect_sense_csv, package)
            answer = native()
        else:
            collect = partial(collect_pairs_csv, package)
            answer = native("supported", ["supported", "contradicted", "unclear"])
    http.post.return_value = response(answer)
    return partial(collect, out, model="d1-3b", http=http), out, http


def test_reordered_choice_in_saved_request_blocks_resume(campaign):
    collect, out, http = campaign
    collect()
    path = next((out / "records").glob("*.json"))
    receipt = json.loads(path.read_text())
    question = receipt["request"]["questions"]["compatibility"]
    question["criteria"] = dict(reversed(list(question["criteria"].items())))
    path.write_text(json.dumps(receipt))
    http.reset_mock()
    with pytest.raises(ValueError, match="order|request"):
        collect()
    assert not http.mock_calls


def test_orphan_predictions_are_rejected_without_creating_a_manifest(campaign):
    collect, out, http = campaign
    out.mkdir()
    (out / "predictions.csv").write_bytes(b"archived")
    with pytest.raises(ValueError, match="checkpoint|manifest"):
        collect()
    assert not (out / "manifest.json").exists()
    assert (out / "predictions.csv").read_bytes() == b"archived"
    assert not http.mock_calls


def test_interrupted_csv_publication_preserves_previous_export(campaign, monkeypatch):
    import csv

    collect, out, http = campaign
    expected = collect()
    saved = out / "predictions.csv"
    previous = saved.read_bytes()
    http.reset_mock()

    def disk_full(*args):
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(csv.DictWriter, "writerows", disk_full)
        with pytest.raises(OSError, match="disk full"):
            collect()
    assert saved.read_bytes() == previous
    assert collect() == expected
    assert not http.mock_calls


def test_local_abstention_cannot_contain_a_model_response(tmp_path):
    package, _ = pack(tmp_path, senses=[])
    http = session()
    out = tmp_path / "out"
    collect_sense_csv(package, out, model="d1-3b", http=http)
    path = next((out / "records").glob("*.json"))
    receipt = json.loads(path.read_text())
    receipt["response"] = "unexpected"
    path.write_text(json.dumps(receipt))
    with pytest.raises(ValueError, match="abstention"):
        collect_sense_csv(package, out, model="d1-3b", http=http)
    assert not http.mock_calls
