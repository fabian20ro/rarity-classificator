import json
from classificator.evaluation.dataset import read_bound_manifest

from tests.test_occurrence_evidence import fixture, sense, ro_detector
from tests.test_usage_evidence import read
from tests.test_d1_usage import session
from tests.test_d1_scorer import response
from classificator.evaluation.occurrence_evidence import build_occurrence_evidence


def pack(root, **kwargs):
    ctx, lex, base = fixture(root, **kwargs)
    from tests.test_exact_form import write_csv

    rows = read(base)
    for row in rows:
        row.update(
            spelling_prediction="compatible",
            category_compatibility="compatible",
            sense_prediction="compatible",
        )
    write_csv(base, rows)
    out = root / "evidence"
    build_occurrence_evidence(ctx, lex, base, out, detector=ro_detector, model={})
    return out, base


def native(label="S1", labels=("S1", "none_supported", "unclear")):
    return dict(
        answers=dict(
            compatibility=dict(
                type="choice",
                choice=label,
                probabilities={k: 1.0 if k == label else 0.0 for k in labels},
            )
        ),
        usage=dict(input_tokens=100),
    )


def test_csv_to_native_sense_choice_uses_exact_offset_and_all_local_senses_without_audit(tmp_path):
    from classificator.evaluation.d1_sense import collect_sense_csv

    evidence, base = pack(tmp_path, senses=[sense(), sense("adjectiv")])
    http = session()
    http.post.return_value = response(native(labels=["S1", "S2", "none_supported", "unclear"]))
    rows = collect_sense_csv(evidence, tmp_path / "campaign", model="d1-3b", http=http)
    request = http.post.call_args.kwargs["json"]
    assert request["state"]["occurrence"] == dict(text="formă", start=0, end=5, before="", after="")
    assert request["state"]["context"] == "formă"
    assert [c["id"] for c in request["state"]["candidates"]] == ["S1", "S2"]
    assert request["state"]["candidates"][1]["pos"] == "adjectiv"
    assert set(request["questions"]["compatibility"]["criteria"]) == {
        "S1",
        "S2",
        "none_supported",
        "unclear",
    }
    assert not any(
        k in json.dumps(request)
        for k in [
            "AUDIT_SECRET",
            "reference",
            "review_decision",
            "quality_flags",
            "language_local",
            "rarity",
        ]
    )
    assert rows[0]["prediction"] == "compatible"
    assert rows[0]["selected_sense_index"] == 0


import pytest


def test_missing_senses_stay_unclear_without_any_model_access(tmp_path):
    from classificator.evaluation.d1_sense import collect_sense_csv

    evidence, _ = pack(tmp_path, senses=[])
    http = session()
    rows = collect_sense_csv(evidence, tmp_path / "campaign", model="d1-3b", http=http)
    http.get.assert_not_called()
    http.post.assert_not_called()
    assert rows[0]["prediction"] == "unclear"
    assert rows[0]["status"] == "no_local_senses"
    assert rows[0]["probabilities_json"] == "{}"


def test_successful_resume_replays_and_failed_receipts_block_new_calls(tmp_path):
    from classificator.evaluation.d1_sense import collect_sense_csv

    evidence, _ = pack(tmp_path)
    http = session()
    http.post.return_value = response(native())
    out = tmp_path / "campaign"
    collect_sense_csv(evidence, out, model="d1-3b", http=http)
    http.reset_mock()
    collect_sense_csv(evidence, out, model="d1-3b", http=http)
    http.get.assert_not_called()
    http.post.assert_not_called()
    http.post.return_value = response({})
    with pytest.raises(RuntimeError, match="failed"):
        collect_sense_csv(evidence, tmp_path / "bad", model="d1-3b", http=http)
    http.reset_mock()
    with pytest.raises(RuntimeError, match="checkpoint"):
        collect_sense_csv(evidence, tmp_path / "bad", model="d1-3b", http=http)
    http.post.assert_not_called()


@pytest.mark.parametrize(
    "label,expected", [("none_supported", "incompatible"), ("unclear", "unclear")]
)
def test_none_supported_and_unclear_remain_distinct(tmp_path, label, expected):
    from classificator.evaluation.d1_sense import collect_sense_csv

    evidence, _ = pack(tmp_path)
    http = session()
    http.post.return_value = response(native(label))
    rows = collect_sense_csv(evidence, tmp_path / "out", model="d1-3b", http=http)
    assert rows[0]["prediction"] == expected
    assert rows[0]["selected_sense_index"] == ""


def test_equal_probability_choices_abstain(tmp_path):
    from classificator.evaluation.d1_sense import collect_sense_csv

    evidence, _ = pack(tmp_path)
    http = session()
    value = native()
    value["answers"]["compatibility"]["probabilities"] = dict(S1=0.5, none_supported=0, unclear=0.5)
    http.post.return_value = response(value)
    assert (
        collect_sense_csv(evidence, tmp_path / "out", model="d1-3b", http=http)[0]["choice"]
        == "unclear"
    )


def test_missing_local_sense_link_is_not_silently_omitted_from_the_prompt(tmp_path):
    from classificator.evaluation.d1_sense import collect_sense_csv
    from classificator.evaluation.dataset import _sha256
    from tests.test_exact_form import write_csv

    evidence, _ = pack(tmp_path, senses=[sense(), sense("adjectiv")])
    path = evidence / "links.csv"
    rows = read(path)
    write_csv(path, rows[:1])
    manifest = json.loads((evidence / "manifest.json").read_text())
    manifest["artifacts"]["links.csv"] = _sha256(path)
    (evidence / "manifest.json").write_text(json.dumps(manifest))
    http = session()
    with pytest.raises(ValueError, match="sense"):
        collect_sense_csv(evidence, tmp_path / "out", model="d1-3b", http=http)
    http.get.assert_not_called()
    http.post.assert_not_called()


def test_offline_report_keeps_sense_selection_separate_from_aggregate_audit(tmp_path):
    from classificator.evaluation.d1_sense import collect_sense_csv, compare_sense_csv

    evidence, base = pack(tmp_path)
    http = session()
    http.post.return_value = response(native("none_supported"))
    collect_sense_csv(evidence, tmp_path / "campaign", model="d1-3b", http=http)
    report = compare_sense_csv(evidence, tmp_path / "campaign", base, tmp_path / "report")
    row = read(tmp_path / "report/comparison.csv")[0]
    assert row["sense_prediction"] == "incompatible"
    assert row["hybrid_prediction"] == "incompatible"
    assert report["cohorts"]["150"]["hybrid"]["eligible_acceptances_lost"] == 1
    assert report["cohorts"]["50"]["hybrid"]["metrics"]["n"] == 0
    assert report["sense_id_accuracy"] is None
    assert report["promotion"] == "none_development_diagnostic"


def test_preparation_freezes_dynamic_questions_and_budget_before_model_loading(tmp_path):
    from scripts.prepare_d1_sense import prepare
    from classificator.evaluation.dataset import _sha256
    from tests.test_exact_form import write_csv

    evidence, base = pack(tmp_path)
    prior = tmp_path / "prior"
    prior.mkdir()
    protected = read_bound_manifest(evidence / "manifest.json")["inputs"]
    (prior / "protected-inputs.json").write_text(json.dumps(protected))
    write_csv(prior / "context-budget.csv", [dict(context_id="c1", historical_tokens=100)])
    (prior / "protocol.json").write_text(
        json.dumps(
            dict(
                kind="observed-pos-v1",
                model="d1-3b",
                model_file="/unused/model.gguf",
                model_file_sha256="a" * 64,
                runtime=dict(
                    context_length=16384,
                    parallel=1,
                    eval_batch_size=16384,
                    physical_batch_size=16384,
                ),
                inputs={
                    name: _sha256(prior / name)
                    for name in ["protected-inputs.json", "context-budget.csv"]
                },
            )
        )
    )
    protocol = prepare(prior, evidence, tmp_path / "run")
    assert protocol["kind"] == "occurrence-sense-v1"
    assert protocol["max_requests"] == 1
    assert protocol["occurrences"] == 1
    assert protocol["context_budget_max"] < 16384
    assert json.loads((tmp_path / "run/questions/sense.json").read_text())["type"] == "choice"
    with pytest.raises(FileExistsError):
        prepare(prior, evidence, tmp_path / "run")


@pytest.mark.parametrize("damage", ["frozen", "checkpoint"])
def test_runner_rejects_changed_dynamic_request_before_loading_any_model(tmp_path, damage):
    from scripts.prepare_d1_sense import prepare
    from scripts.run_d1_score_experiment import main
    from classificator.evaluation.dataset import _sha256
    from tests.test_exact_form import write_csv

    evidence, _ = pack(tmp_path)
    prior = tmp_path / "prior"
    prior.mkdir()
    model_file = tmp_path / "model.gguf"
    model_file.write_bytes(b"fixture")
    (prior / "protected-inputs.json").write_text(
        json.dumps(read_bound_manifest(evidence / "manifest.json")["inputs"])
    )
    write_csv(prior / "context-budget.csv", [dict(context_id="c1", historical_tokens=100)])
    (prior / "protocol.json").write_text(
        json.dumps(
            dict(
                kind="observed-pos-v1",
                model="d1-3b",
                model_file=str(model_file),
                model_file_sha256=_sha256(model_file),
                runtime=dict(context_length=16384, parallel=1),
                inputs={
                    n: _sha256(prior / n) for n in ["protected-inputs.json", "context-budget.csv"]
                },
            )
        )
    )
    run = tmp_path / "run"
    prepare(prior, evidence, run)
    frozen = json.loads((run / "frozen-requests.json").read_text())
    if damage == "checkpoint":
        records = run / "campaigns/all/sense/records"
        records.mkdir(parents=True)
        (records / (frozen[0]["record_id"] + ".json")).write_text('{"status":"started"}')
        with pytest.raises(ValueError, match="checkpoint"):
            main(run)
        assert not (run / "load.json").exists()
        return
    frozen[0]["state"]["context"] = "changed"
    (run / "frozen-requests.json").write_text(json.dumps(frozen))
    protocol = json.loads((run / "protocol.json").read_text())
    protocol["inputs"]["frozen-requests.json"] = _sha256(run / "frozen-requests.json")
    (run / "protocol.json").write_text(json.dumps(protocol))
    with pytest.raises(ValueError, match="Frozen sense requests"):
        main(run)
    assert not (run / "load.json").exists()


@pytest.mark.parametrize("offset", [-5, 99])
def test_invalid_offset_fails_before_model_access(tmp_path, offset):
    from classificator.evaluation.d1_sense import collect_sense_csv
    from classificator.evaluation.dataset import _sha256
    from tests.test_exact_form import write_csv

    evidence, _ = pack(tmp_path)
    p = evidence / "occurrences.csv"
    rows = read(p)
    rows[0]["start"] = offset
    write_csv(p, rows)
    manifest = json.loads((evidence / "manifest.json").read_text())
    manifest["artifacts"]["occurrences.csv"] = _sha256(p)
    (evidence / "manifest.json").write_text(json.dumps(manifest))
    http = session()
    with pytest.raises(ValueError):
        collect_sense_csv(evidence, tmp_path / "out", model="d1-3b", http=http)
    http.get.assert_not_called()


def test_foreign_choice_id_cannot_be_silently_repaired(tmp_path):
    from classificator.evaluation.d1_sense import collect_sense_csv

    evidence, _ = pack(tmp_path)
    http = session()
    http.post.return_value = response(native("S0", ["S0", "none_supported", "unclear"]))
    with pytest.raises(RuntimeError, match="failed"):
        collect_sense_csv(evidence, tmp_path / "out", model="d1-3b", http=http)
    assert not (tmp_path / "out/predictions.csv").exists()


def runtime_fixture(tmp_path):
    from scripts.prepare_d1_sense import prepare
    from classificator.evaluation.d1_sense import collect_sense_csv
    from classificator.evaluation.dataset import _sha256
    from tests.test_exact_form import write_csv

    evidence, base = pack(tmp_path)
    prior = tmp_path / "prior"
    prior.mkdir()
    weight = tmp_path / "model.gguf"
    weight.write_bytes(b"fixture")
    (prior / "protected-inputs.json").write_text(
        json.dumps(read_bound_manifest(evidence / "manifest.json")["inputs"])
    )
    write_csv(prior / "context-budget.csv", [dict(context_id="c1", historical_tokens=100)])
    (prior / "protocol.json").write_text(
        json.dumps(
            dict(
                kind="observed-pos-v1",
                model="d1-3b",
                model_file=str(weight),
                model_file_sha256=_sha256(weight),
                runtime=dict(context_length=16384, parallel=1),
                inputs={
                    n: _sha256(prior / n) for n in ["protected-inputs.json", "context-budget.csv"]
                },
            )
        )
    )
    run = tmp_path / "run"
    protocol = prepare(prior, evidence, run)
    http = session()
    http.post.return_value = response(native())
    campaign = run / "campaigns/all/sense"
    collect_sense_csv(
        evidence,
        campaign,
        model=protocol["model"],
        http=http,
        runtime=dict(
            protocol_sha256=_sha256(run / "protocol.json"),
            runner_sha256=_sha256(
                __import__("pathlib").Path(__file__).resolve().parents[1]
                / "scripts/run_d1_score_experiment.py"
            ),
            runtime_inventory="fixture",
            model_file_sha256=protocol["model_file_sha256"],
            load_config=protocol["runtime"],
        ),
    )
    receipt = json.loads(next((campaign / "records").glob("*.json")).read_text())
    files = {
        "load.json": dict(instance_id=receipt["request"]["model"], load_config=protocol["runtime"]),
        "post-run.json": dict(models=dict(models=[])),
        "transfers.jsonl": dict(at=1, word="formă"),
        "completed-transfers.jsonl": dict(start=1, finish=2, status=200),
    }
    for name, value in files.items():
        (run / name).write_text(json.dumps(value) + "\n")
    (run / "memory.jsonl").write_text(
        "\n".join(
            json.dumps(
                dict(
                    stage=stage,
                    available_proxy_bytes=15 * 2**30,
                    os_free_proxy_bytes=15 * 2**30,
                    os_free_percentage=50,
                )
            )
            for stage in ["before-load", "before-request"]
        )
        + "\n"
    )
    return run


def test_resource_verifier_replays_native_results_without_model_access(tmp_path):
    from scripts.compare_d1_sense import compare

    run = runtime_fixture(tmp_path)
    report = compare(run, tmp_path / "verified")
    assert report["native_requests"] == 1
    verified = json.loads((tmp_path / "verified/verification.json").read_text())
    assert verified["status"] == "PASS"
    assert verified["max_input_tokens"] == 100
    assert verified["sequential_nonoverlap"] is True


@pytest.mark.parametrize("failure", ["tokens", "memory", "instance", "transfer", "loaded"])
def test_resource_verifier_rejects_invalid_runtime_proof(tmp_path, failure):
    from scripts.compare_d1_sense import compare

    run = runtime_fixture(tmp_path)
    if failure in {"tokens", "instance"}:
        path = next((run / "campaigns/all/sense/records").glob("*.json"))
        value = json.loads(path.read_text())
        if failure == "tokens":
            native_response = json.loads(value["response"])
            native_response["usage"]["input_tokens"] = 17000
            value["response"] = json.dumps(native_response)
        else:
            value["model_identity"]["loaded_instances"][0]["id"] = "foreign"
    elif failure == "memory":
        path = run / "memory.jsonl"
        value = dict(
            stage="before-load",
            available_proxy_bytes=1,
            os_free_proxy_bytes=1,
            os_free_percentage=1,
        )
    elif failure == "transfer":
        path = run / "completed-transfers.jsonl"
        value = dict(start=1, finish=2, status=500)
    else:
        path = run / "post-run.json"
        instance = json.loads((run / "load.json").read_text())["instance_id"]
        value = dict(models=dict(models=[dict(loaded_instances=[dict(id=instance)])]))
    path.write_text(json.dumps(value) + "\n")
    with pytest.raises(ValueError):
        compare(run, tmp_path / "verified")
    assert not (tmp_path / "verified").exists()


def test_candidate_preserves_parent_definition_for_anaphoric_senses(tmp_path):
    from classificator.evaluation.d1_sense import collect_sense_csv

    local = sense()
    local.update(
        definition="Plantă din această familie.",
        context=["Familie de conifere."],
        context_incomplete=False,
    )
    evidence, _ = pack(tmp_path, senses=[local])
    http = session()
    http.post.return_value = response(native())
    collect_sense_csv(evidence, tmp_path / "out", model="d1-3b", http=http)
    candidate = http.post.call_args.kwargs["json"]["state"]["candidates"][0]
    assert candidate["context"] == ["Familie de conifere."]
    assert candidate["context_incomplete"] is False


@pytest.mark.parametrize(
    "second,expected",
    [("S1", "compatible"), ("none_supported", "incompatible"), ("unclear", "unclear")],
)
def test_multiple_occurrences_are_queried_individually_and_aggregated_conservatively(
    tmp_path, second, expected
):
    from classificator.evaluation.d1_sense import collect_sense_csv, compare_sense_csv

    from tests.test_exact_form import write_csv

    ctx, lex, base = fixture(tmp_path, text="formă și formă")
    controls = read(base)
    tokens = json.loads(controls[0]["occurrences_json"])
    controls[0].update(
        occurrences_json=json.dumps(tokens + [dict(tokens[0], start=9, end=14)]),
        alignment="repeated_same_category",
        spelling_prediction="compatible",
        category_compatibility="compatible",
        sense_prediction="compatible",
    )
    write_csv(base, controls)
    evidence = tmp_path / "evidence"
    build_occurrence_evidence(ctx, lex, base, evidence, detector=ro_detector, model={})
    http = session()
    http.post.side_effect = [response(native()), response(native(second))]
    collect_sense_csv(evidence, tmp_path / "campaign", model="d1-3b", http=http)
    offsets = [
        call.kwargs["json"]["state"]["occurrence"]["start"] for call in http.post.call_args_list
    ]
    assert offsets == [0, 9]
    compare_sense_csv(evidence, tmp_path / "campaign", base, tmp_path / "report")
    row = read(tmp_path / "report/comparison.csv")[0]
    assert row["occurrences"] == "2"
    assert row["sense_prediction"] == expected
