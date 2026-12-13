import json

from classificator.evaluation.d1_compatibility import collect_compatibility_csv
from tests.test_d1_usage import fixture, session
from tests.test_d1_scorer import response
from tests.test_usage_evidence import read


def native():
    return dict(
        answers=dict(
            compatibility=dict(
                type="choice",
                choice="unclear",
                probabilities=dict(compatible=0.2, incompatible=0.1, unclear=0.7),
            )
        ),
        usage=dict(input_tokens=120),
    )


def test_context_csv_to_native_choice_preserves_unclear_without_a_rarity_score(tmp_path):
    vocab, pack = fixture(tmp_path)
    http = session()
    http.post.return_value = response(native())
    collect_compatibility_csv(vocab, pack, tmp_path / "out", model="d1-3b", http=http)
    sent = http.post.call_args.kwargs["json"]
    assert set(sent["state"]) == {"word", "lexical", "context"}
    assert sent["state"]["word"] == "ață"
    assert sent["state"]["context"] == "Fir de ață albă."
    assert sent["state"]["lexical"]["valid_pos"] == ["substantiv feminin"]
    assert set(sent["questions"]) == {"compatibility"}
    assert sent["questions"]["compatibility"]["type"] == "choice"
    assert set(sent["questions"]["compatibility"]["criteria"]) == {
        "compatible",
        "incompatible",
        "unclear",
    }
    assert all(
        s not in json.dumps(sent["state"])
        for s in [
            "review_decision",
            "observed_pos",
            "reason",
            "eligible",
            "frequency",
            "human_level",
        ]
    )
    rows = read(tmp_path / "out/predictions.csv")
    assert len(rows) == 1
    assert rows[0]["prediction"] == "unclear"
    assert "rarity_level" not in rows[0]
    assert float(rows[0]["p_unclear"]) == 0.7


def test_replay_reuses_receipts_and_rejects_changed_or_failed_checkpoints(tmp_path):
    vocab, pack = fixture(tmp_path)
    http = session()
    http.post.return_value = response(native())
    out = tmp_path / "out"
    collect_compatibility_csv(vocab, pack, out, model="d1-3b", http=http)
    http.reset_mock()
    collect_compatibility_csv(vocab, pack, out, model="d1-3b", http=http)
    http.post.assert_not_called()
    http.get.assert_not_called()
    import pytest

    with pytest.raises(ValueError, match="changed"):
        collect_compatibility_csv(vocab, pack, out, model="other", http=http)
    path = next((out / "records").glob("*.json"))
    receipt = json.loads(path.read_text())
    receipt["request"]["state"]["word"] = "ata"
    path.write_text(json.dumps(receipt))
    with pytest.raises(ValueError, match="checkpoint"):
        collect_compatibility_csv(vocab, pack, out, model="d1-3b", http=http)


import pytest


@pytest.mark.parametrize("defect", ["keys", "nan", "sum", "choice", "type", "duplicate"])
def test_invalid_native_answer_stops_and_cannot_resume_silently(tmp_path, defect):
    vocab, pack = fixture(tmp_path)
    value = native()
    a = value["answers"]["compatibility"]
    if defect == "keys":
        a["probabilities"]["extra"] = 0
    if defect == "nan":
        a["probabilities"]["unclear"] = float("nan")
    if defect == "sum":
        a["probabilities"]["unclear"] = 0.5
    if defect == "choice":
        a["choice"] = "compatible"
    if defect == "type":
        a["type"] = "score"
    http = session()
    http.post.return_value = response(value)
    if defect == "duplicate":
        http.post.return_value.text = '{"answers": {}, "answers": {}}'
    kw = dict(model="d1-3b", http=http)
    with pytest.raises(RuntimeError, match="failed"):
        collect_compatibility_csv(vocab, pack, tmp_path / "out", **kw)
    assert len(list((tmp_path / "out/records").glob("*.json"))) == 1
    assert not (tmp_path / "out/predictions.csv").exists()
    http.reset_mock()
    with pytest.raises(RuntimeError, match="checkpoint"):
        collect_compatibility_csv(vocab, pack, tmp_path / "out", **kw)
    http.post.assert_not_called()


def test_rejected_and_unresolved_contexts_are_not_filtered_or_leaked(tmp_path):
    from tests.test_usage_evidence import setup, add_contexts
    from classificator.evaluation.usage_evidence import build_usage_evidence
    from tests.test_exact_form import write_csv

    args = setup(tmp_path)
    add_contexts(
        args,
        [
            dict(
                word="ata",
                url=f"https://example.ro/{i}",
                year="2021",
                sha256=str(i) * 64,
                context=t,
            )
            for i, t in enumerate(["ata din mosor", "o ata", "ata la joc"], 1)
        ],
        [("rejected", "SECRET1"), ("unresolved", "SECRET2"), ("eligible", "SECRET3")],
    )
    pack = tmp_path / "pack"
    build_usage_evidence(*args, pack)
    vocab = tmp_path / "vocabulary.csv"
    write_csv(vocab, [dict(word_id=1, word="ata", type="N"), dict(word_id=2, word="ață", type="N")])
    http = session()
    http.post.return_value = response(native())
    rows = collect_compatibility_csv(vocab, pack, tmp_path / "out", model="d1-3b", http=http)
    # Source retains its bounded witnesses; collector includes every retained decision.
    contexts = read(pack / "contexts.csv")
    assert len(rows) == len(contexts)
    assert {r["context_id"] for r in rows} == {r["context_id"] for r in contexts}
    assert len({r["word_id"] for r in rows}) == 1
    assert "SECRET" not in json.dumps(http.post.call_args_list, default=str)
    assert "observed_pos" not in json.dumps(http.post.call_args_list, default=str)


def test_report_joins_reference_only_after_collection_and_checks_receipts(tmp_path):
    from classificator.evaluation.d1_compatibility import compare_compatibility_csv

    vocab, pack = fixture(tmp_path)
    http = session()
    http.post.return_value = response(native())
    collect_compatibility_csv(vocab, pack, tmp_path / "out", model="d1-3b", http=http)
    result = compare_compatibility_csv(vocab, pack, tmp_path / "out", tmp_path / "report")
    all_rows = result["all"]
    assert all_rows["n"] == 1
    assert all_rows["confusion"]["compatible"]["unclear"] == 1
    assert all_rows["agreement"] == 0
    assert all_rows["abstentions"] == 1
    assert all_rows["compatible_precision"] is None
    assert result["reference"] == "previous_assistant_audit_not_independent_human_gold"
    path = tmp_path / "out/predictions.csv"
    path.write_text(path.read_text().replace(",unclear,", ",compatible,"))
    with pytest.raises(ValueError, match="prediction"):
        compare_compatibility_csv(vocab, pack, tmp_path / "out", tmp_path / "bad")
    assert not (tmp_path / "bad/report.json").exists()


@pytest.mark.parametrize("axes, observed", [(False, False), (True, False), (False, True)])
def test_prepare_freezes_all_contexts_and_fails_before_run_if_token_budget_exceeded(
    tmp_path, axes, observed
):
    import importlib.util
    from pathlib import Path
    from classificator.evaluation.d1_usage import usage_inputs
    from classificator.evaluation.dataset import _sha256
    from shutil import copyfile

    spec = importlib.util.spec_from_file_location(
        "prepare_semantic", Path(__file__).parents[1] / "scripts/prepare_d1_compatibility.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    vocab, pack = fixture(tmp_path)
    prior = tmp_path / "prior"
    folder = prior / "inputs/150"
    folder.mkdir(parents=True)
    copyfile(vocab, folder / "vocabulary.csv")
    model = tmp_path / "model.gguf"
    model.write_bytes(b"fixture")
    (prior / "protocol.json").write_text(
        json.dumps(
            dict(
                kind="usage-v1",
                inputs={},
                model="d1-3b",
                model_file=str(model),
                model_file_sha256=_sha256(model),
                runtime=dict(context_length=16384),
            )
        )
    )
    (prior / "protected-inputs.json").write_text("{}")
    _, lexical = usage_inputs(vocab, pack, "A")
    records = prior / "campaigns/150/A/records"
    records.mkdir(parents=True)
    receipt = records / "2.json"
    receipt.write_text(
        json.dumps(
            dict(
                request=dict(state=dict(word="ață", evidence=lexical[2])),
                response=json.dumps(dict(usage=dict(input_tokens=120))),
            )
        )
    )
    baseline_dir = tmp_path / "baseline"
    if axes or observed:
        (baseline_dir / "inputs/all").mkdir(parents=True)
        copyfile(vocab, baseline_dir / "inputs/all/vocabulary.csv")
        http = session()
        http.post.return_value = response(native())
        collect_compatibility_csv(
            baseline_dir / "inputs/all/vocabulary.csv",
            pack,
            baseline_dir / ("campaigns/all/spelling" if observed else "campaigns/all/semantic"),
            model="d1-3b",
            http=http,
        )
        (baseline_dir / "protocol.json").write_text(
            json.dumps(
                dict(
                    json.loads((prior / "protocol.json").read_text()),
                    kind="context-axes-v1" if observed else "compatibility-v1",
                )
            )
        )
    opts = dict(
        axes=axes,
        observed=observed,
        baseline_dir=baseline_dir if axes or observed else None,
        baseline_revision="abcdef0" if axes or observed else None,
    )
    result = module.prepare(prior, pack, tmp_path / "run", **opts)
    assert result["max_requests"] == (3 if axes else 1)
    assert result["kind"] == (
        "observed-pos-v1" if observed else "context-axes-v1" if axes else "compatibility-v1"
    )
    assert result["context_budget_max"] < 16384
    if axes or observed:
        protocol_path = baseline_dir / "protocol.json"
        original = protocol_path.read_text()
        changed = json.loads(original)
        changed["model"] = "different-model"
        protocol_path.write_text(json.dumps(changed))
        with pytest.raises(ValueError, match="Baseline.*configuration"):
            module.prepare(prior, pack, tmp_path / "incomparable", **opts)
        protocol_path.write_text(original)
    receipt.write_text(receipt.read_text().replace("120", "16000"))
    with pytest.raises(ValueError, match="budget"):
        module.prepare(prior, pack, tmp_path / "too-large", **opts)
    assert not (tmp_path / "too-large").exists()


@pytest.mark.parametrize("defect", ["manifest_sources", "model", "identity"])
def test_report_rejects_misattributed_provenance(tmp_path, defect):
    from classificator.evaluation.d1_compatibility import compare_compatibility_csv

    vocab, pack = fixture(tmp_path)
    http = session()
    http.post.return_value = response(native())
    out = tmp_path / "out"
    collect_compatibility_csv(vocab, pack, out, model="d1-3b", http=http)
    path = (
        out / "manifest.json"
        if defect == "manifest_sources"
        else next((out / "records").glob("*.json"))
    )
    value = json.loads(path.read_text())
    if defect == "manifest_sources":
        value["inputs"] = {}
    elif defect == "model":
        value["request"]["model"] = "other-instance"
    else:
        value["model_identity"]["key"] = "other-model"
    path.write_text(json.dumps(value))
    with pytest.raises(ValueError):
        compare_compatibility_csv(vocab, pack, out, tmp_path / "report")
    assert not (tmp_path / "report/report.json").exists()


@pytest.mark.parametrize("damage", ["model", "missing"])
def test_resume_validates_saved_model_and_published_receipts_before_http(tmp_path, damage):
    vocab, pack = fixture(tmp_path)
    http = session()
    http.post.return_value = response(native())
    out = tmp_path / "out"
    collect_compatibility_csv(vocab, pack, out, model="d1-3b", http=http)
    path = next((out / "records").glob("*.json"))
    if damage == "missing":
        path.unlink()
    else:
        receipt = json.loads(path.read_text())
        receipt["request"]["model"] = "stale"
        path.write_text(json.dumps(receipt))
    http.reset_mock()
    with pytest.raises(ValueError):
        collect_compatibility_csv(vocab, pack, out, model="d1-3b", http=http)
    assert not http.mock_calls
