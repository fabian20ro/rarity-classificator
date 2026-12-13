import json
import pytest
from tests.test_d1_sense import pack, native
from tests.test_occurrence_evidence import sense
from tests.test_d1_usage import session
from tests.test_d1_scorer import response
from tests.test_usage_evidence import read


def test_pair_inputs_preserve_all_senses_and_both_explicit_orders_without_audit(tmp_path):
    from classificator.evaluation.d1_sense_pairs import pair_inputs

    parent = sense()
    parent["context"] = ["Definiție părinte."]
    package, _ = pack(tmp_path, senses=[parent, sense("adjectiv")])
    rows, selected, hashes = pair_inputs(package)
    assert len(rows) == 4
    assert len({r["request_id"] for r in rows}) == 4
    assert {r["variant"] for r in rows} == {"normal", "reverse"}
    assert {r["sense_index"] for r in rows} == {0, 1}
    assert rows[0]["state"]["occurrence"]["text"] == "formă"
    assert "candidates" not in rows[0]["state"]
    assert any(r["state"]["candidate"]["context"] == ["Definiție părinte."] for r in rows)
    for r in rows:
        assert list(r["question"]["criteria"]) == (
            ["supported", "contradicted", "unclear"]
            if r["variant"] == "normal"
            else ["unclear", "contradicted", "supported"]
        )
        assert "AUDIT_SECRET" not in json.dumps(r["state"])
        assert "reference" not in r["state"]
    assert selected[0]["pair_calls"] == 2
    assert hashes


def test_pair_collector_saves_native_orders_and_replays_without_model_access(tmp_path):
    from classificator.evaluation.d1_sense_pairs import collect_pairs_csv

    package, _ = pack(tmp_path)
    http = session()
    http.post.return_value = response(native("supported", ["supported", "contradicted", "unclear"]))
    out = tmp_path / "campaign"
    rows = collect_pairs_csv(package, out, model="d1-3b", http=http)
    assert len(rows) == 2
    assert {r["prediction"] for r in rows} == {"supported"}
    assert {
        tuple(call.kwargs["json"]["questions"]["compatibility"]["criteria"])
        for call in http.post.call_args_list
    } == {("supported", "contradicted", "unclear"), ("unclear", "contradicted", "supported")}
    http.reset_mock()
    assert collect_pairs_csv(package, out, model="d1-3b", http=http) == rows
    http.get.assert_not_called()
    http.post.assert_not_called()
    p = next((out / "records").glob("*.json"))
    value = json.loads(p.read_text())
    criteria = value["request"]["questions"]["compatibility"]["criteria"]
    value["request"]["questions"]["compatibility"]["criteria"] = dict(
        reversed(list(criteria.items()))
    )
    p.write_text(json.dumps(value))
    with pytest.raises(ValueError, match="order|request"):
        collect_pairs_csv(package, out, model="d1-3b", http=http)
    http.post.assert_not_called()


def test_pair_comparison_accepts_one_supported_alternative_despite_other_contradictions(tmp_path):
    from classificator.evaluation.d1_sense_pairs import collect_pairs_csv, compare_pairs_csv
    from classificator.evaluation.d1_sense import collect_sense_csv

    package, baseline = pack(tmp_path, senses=[sense(), sense("adjectiv")])
    old = session()
    old.post.return_value = response(native("S1", ["S1", "S2", "none_supported", "unclear"]))
    collect_sense_csv(package, tmp_path / "old", model="d1-3b", http=old)
    http = session()

    def reply(*args, **kwargs):
        label = (
            "supported"
            if kwargs["json"]["state"]["candidate"]["pos"] == "adjectiv"
            else "contradicted"
        )
        return response(native(label, ["supported", "contradicted", "unclear"]))

    http.post.side_effect = reply
    collect_pairs_csv(package, tmp_path / "pairs", model="d1-3b", http=http)
    report = compare_pairs_csv(
        package, tmp_path / "old", tmp_path / "pairs", baseline, tmp_path / "report"
    )
    row = read(tmp_path / "report/comparison.csv")[0]
    assert row["normal_prediction"] == "compatible"
    assert row["reverse_prediction"] == "compatible"
    assert row["consensus_prediction"] == "compatible"
    assert report["order"]["pairs"] == 2
    assert report["order"]["disagreements"] == 0
    assert report["cohorts"]["150"]["normal"]["metrics"]["n"] == 1
    assert report["cohorts"]["50"]["normal"]["metrics"]["n"] == 0


def test_historical_control_verification_pins_archived_runner_instead_of_current(
    tmp_path, monkeypatch
):
    from pathlib import Path
    import hashlib
    from tests.test_d1_sense import runtime_fixture
    from scripts.compare_d1_sense import compare
    from classificator.evaluation.dataset import _sha256

    run = runtime_fixture(tmp_path)
    path = run / "protocol.json"
    protocol = json.loads(path.read_text())
    root = Path(__file__).resolve().parents[1]
    files = {
        str(Path(p).relative_to(root)): Path(p).read_bytes() for p in protocol["implementation"]
    }
    runner = root / "scripts/run_d1_score_experiment.py"
    archived = b"archived runner fixture\n"
    files["scripts/run_d1_score_experiment.py"] = archived
    protocol["implementation"][str(runner)] = hashlib.sha256(archived).hexdigest()
    path.write_text(json.dumps(protocol))
    cp = run / "campaigns/all/sense/manifest.json"
    config = json.loads(cp.read_text())
    config["runtime"].update(
        protocol_sha256=_sha256(path), runner_sha256=protocol["implementation"][str(runner)]
    )
    cp.write_text(json.dumps(config))

    def git(args, **kwargs):
        if args[1] == "rev-parse":
            return "a" * 40 + "\n"
        return files[args[2].split(":", 1)[1]]

    monkeypatch.setattr("subprocess.check_output", git)
    result = compare(run, tmp_path / "verified", implementation_revision="a" * 40)
    assert result["native_requests"] == 1
    files["scripts/run_d1_score_experiment.py"] = b"changed"
    with pytest.raises(ValueError, match="Historical"):
        compare(run, tmp_path / "bad", implementation_revision="a" * 40)


def test_preparation_freezes_bounded_pairs_and_original_control_proof(tmp_path):
    from scripts.prepare_d1_sense_pairs import prepare
    from tests.test_d1_sense import runtime_fixture

    run = runtime_fixture(tmp_path)
    result = prepare(run, tmp_path / "pair-run")
    assert result["kind"] == "sense-pairs-v1"
    assert result["max_requests"] == 2
    assert result["pairs"] == 1
    assert result["runtime"]["parallel"] == 1
    assert result["context_budget_max"] < 16384
    frozen = json.loads((tmp_path / "pair-run/frozen-requests.json").read_text())
    assert {r["variant"] for r in frozen} == {"normal", "reverse"}
    assert (tmp_path / "pair-run/control-proof/verification.json").exists()


def test_runner_rejects_criteria_order_drift_before_any_model_loading(tmp_path):
    from tests.test_d1_sense import runtime_fixture
    from scripts.prepare_d1_sense_pairs import prepare
    from scripts.run_d1_score_experiment import main
    from classificator.evaluation.dataset import _sha256

    prior = runtime_fixture(tmp_path)
    run = tmp_path / "pair-run"
    prepare(prior, run)
    p = run / "frozen-requests.json"
    rows = json.loads(p.read_text())
    rows[0]["question"]["criteria"] = dict(reversed(list(rows[0]["question"]["criteria"].items())))
    p.write_text(json.dumps(rows))
    protocol = json.loads((run / "protocol.json").read_text())
    protocol["inputs"]["frozen-requests.json"] = _sha256(p)
    (run / "protocol.json").write_text(json.dumps(protocol))
    with pytest.raises(ValueError, match="Frozen pair"):
        main(run)
    assert not (run / "load.json").exists()


def test_pair_runtime_verifier_replays_both_orders_and_bound_control(tmp_path):
    from pathlib import Path
    import shutil
    from tests.test_d1_sense import runtime_fixture
    from scripts.prepare_d1_sense_pairs import prepare
    from scripts.compare_d1_sense import compare
    from classificator.evaluation.d1_sense_pairs import collect_pairs_csv
    from classificator.evaluation.dataset import _sha256

    prior = runtime_fixture(tmp_path)
    run = tmp_path / "pair-run"
    protocol = prepare(prior, run)
    http = session()
    http.post.return_value = response(native("supported", ["supported", "contradicted", "unclear"]))
    runtime = dict(
        protocol_sha256=_sha256(run / "protocol.json"),
        runner_sha256=_sha256(
            Path(__file__).resolve().parents[1] / "scripts/run_d1_score_experiment.py"
        ),
        runtime_inventory="fixture",
        model_file_sha256=protocol["model_file_sha256"],
        load_config=protocol["runtime"],
    )
    collect_pairs_csv(
        protocol["package_dir"],
        run / "campaigns/all/pairs",
        model="d1-3b",
        http=http,
        runtime=runtime,
    )
    for name in ["load.json", "post-run.json"]:
        shutil.copyfile(prior / name, run / name)
    memories = [json.loads(s) for s in (prior / "memory.jsonl").read_text().splitlines()]
    (run / "memory.jsonl").write_text(
        "\n".join(json.dumps(v) for v in [memories[0], memories[1], memories[1]]) + "\n"
    )
    for name, values in [
        ("transfers.jsonl", [dict(at=1, word="formă"), dict(at=3, word="formă")]),
        (
            "completed-transfers.jsonl",
            [dict(start=1, finish=2, status=200), dict(start=3, finish=4, status=200)],
        ),
    ]:
        (run / name).write_text("\n".join(json.dumps(v) for v in values) + "\n")
    result = compare(run, tmp_path / "verified")
    assert result["requests"] == 2
    assert result["order"]["pairs"] == 1
    assert (
        json.loads((tmp_path / "verified/verification.json").read_text())["sequential_nonoverlap"]
        is True
    )


@pytest.mark.parametrize(
    "normal,reverse,expected",
    [
        ("contradicted", "contradicted", "incompatible"),
        ("unclear", "unclear", "unclear"),
        ("supported", "contradicted", "unclear"),
    ],
)
def test_pair_aggregation_preserves_rejection_abstention_and_order_disagreement(
    tmp_path, normal, reverse, expected
):
    from classificator.evaluation.d1_sense_pairs import collect_pairs_csv, compare_pairs_csv
    from classificator.evaluation.d1_sense import collect_sense_csv

    package, base = pack(tmp_path)
    old = session()
    old.post.return_value = response(native())
    collect_sense_csv(package, tmp_path / "old", model="d1-3b", http=old)
    http = session()

    def reply(*args, **kwargs):
        label = (
            normal
            if list(kwargs["json"]["questions"]["compatibility"]["criteria"])[0] == "supported"
            else reverse
        )
        return response(native(label, ["supported", "contradicted", "unclear"]))

    http.post.side_effect = reply
    collect_pairs_csv(package, tmp_path / "pairs", model="d1-3b", http=http)
    report = compare_pairs_csv(
        package, tmp_path / "old", tmp_path / "pairs", base, tmp_path / "report"
    )
    row = read(tmp_path / "report/comparison.csv")[0]
    assert row["consensus_prediction"] == expected
    assert report["order"]["disagreements"] == int(normal != reverse)


def test_context_budget_never_truncates_alternative_senses(tmp_path):
    from classificator.evaluation.d1_sense_pairs import pair_inputs, POLICY

    package, _ = pack(tmp_path, senses=[sense(), sense("adjectiv")])
    rows, selected, _ = pair_inputs(package, policy=POLICY | dict(pair_budget_per_cell=1))
    assert rows == selected == []


def test_no_definitions_abstain_without_model_access_and_stay_in_report(tmp_path):
    from classificator.evaluation.d1_sense_pairs import collect_pairs_csv, compare_pairs_csv
    from classificator.evaluation.d1_sense import collect_sense_csv

    package, base = pack(tmp_path, senses=[])
    http = session()
    assert collect_pairs_csv(package, tmp_path / "pairs", model="d1-3b", http=http) == []
    collect_sense_csv(package, tmp_path / "old", model="d1-3b", http=http)
    report = compare_pairs_csv(
        package, tmp_path / "old", tmp_path / "pairs", base, tmp_path / "report"
    )
    assert report["automatic_unclear"] == 1
    assert report["requests"] == 0
    assert read(tmp_path / "report/comparison.csv")[0]["normal_prediction"] == "unclear"
    http.get.assert_not_called()
    http.post.assert_not_called()


def test_failed_pair_blocks_implicit_retry_and_invalid_labels_are_not_repaired(tmp_path):
    from classificator.evaluation.d1_sense_pairs import collect_pairs_csv

    package, _ = pack(tmp_path)
    http = session()
    http.post.return_value = response(native("S1"))
    with pytest.raises(RuntimeError, match="failed"):
        collect_pairs_csv(package, tmp_path / "pairs", model="d1-3b", http=http)
    http.reset_mock()
    with pytest.raises(RuntimeError, match="Incomplete"):
        collect_pairs_csv(package, tmp_path / "pairs", model="d1-3b", http=http)
    http.get.assert_not_called()
    http.post.assert_not_called()


def test_pair_probability_tie_abstains(tmp_path):
    from classificator.evaluation.d1_sense_pairs import collect_pairs_csv

    package, _ = pack(tmp_path)
    http = session()
    value = native("supported", ["supported", "contradicted", "unclear"])
    value["answers"]["compatibility"]["probabilities"] = dict(
        supported=0.5, contradicted=0.5, unclear=0
    )
    http.post.return_value = response(value)
    rows = collect_pairs_csv(package, tmp_path / "pairs", model="d1-3b", http=http)
    assert {r["prediction"] for r in rows} == {"unclear"}


def test_selection_and_payload_do_not_depend_on_audit_annotations(tmp_path):
    from classificator.evaluation.d1_sense_pairs import pair_inputs
    from classificator.evaluation.occurrence_evidence import build_occurrence_evidence
    from tests.test_occurrence_evidence import bind_sources, ro_detector
    from tests.test_exact_form import write_csv

    package, base = pack(tmp_path)
    before, selection, _ = pair_inputs(package)
    ctx, lex = tmp_path / "contexts.csv", tmp_path / "lexical.csv"
    contexts = read(ctx)
    contexts[0].update(decision="unresolved", reason="CHANGED_AUDIT")
    write_csv(ctx, contexts)
    controls = read(base)
    controls[0]["reference"] = "unclear"
    write_csv(base, controls)
    bind_sources(ctx, lex, base)
    new = tmp_path / "new-package"
    build_occurrence_evidence(ctx, lex, base, new, detector=ro_detector, model={})
    after, newselection, _ = pair_inputs(new)
    assert after == before
    assert newselection == selection


def test_context_budget_counts_all_repeated_occurrences_before_selection(tmp_path):
    from classificator.evaluation.d1_sense_pairs import pair_inputs, POLICY
    from classificator.evaluation.occurrence_evidence import build_occurrence_evidence
    from tests.test_occurrence_evidence import fixture, ro_detector
    from tests.test_exact_form import write_csv

    ctx, lex, base = fixture(tmp_path, text="formă și formă", senses=[sense(), sense("adjectiv")])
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
    package = tmp_path / "package"
    build_occurrence_evidence(ctx, lex, base, package, detector=ro_detector, model={})
    rows, selected, _ = pair_inputs(package, policy=POLICY | dict(pair_budget_per_cell=3))
    assert rows == selected == []
    rows, selected, _ = pair_inputs(package, policy=POLICY | dict(pair_budget_per_cell=4))
    assert len(rows) == 8
    assert selected[0]["occurrences"] == 2
    assert selected[0]["pair_calls"] == 4


def test_gap_before_later_receipt_never_reissues_a_request(tmp_path):
    from classificator.evaluation.d1_sense_pairs import collect_pairs_csv, pair_inputs

    package, _ = pack(tmp_path)
    http = session()
    http.post.return_value = response(native("supported", ["supported", "contradicted", "unclear"]))
    out = tmp_path / "campaign"
    collect_pairs_csv(package, out, model="d1-3b", http=http)
    rows, _, _ = pair_inputs(package)
    (out / "predictions.csv").unlink()
    (out / "records" / (rows[0]["request_id"] + ".json")).unlink()
    http.reset_mock()
    with pytest.raises(ValueError, match="gap"):
        collect_pairs_csv(package, out, model="d1-3b", http=http)
    assert not http.mock_calls
