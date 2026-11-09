import json

import pytest

from tests.test_d1_sense import pack, native
from tests.test_d1_usage import session
from tests.test_d1_scorer import response
from tests.test_usage_evidence import read
from tests.test_occurrence_evidence import sense
from classificator.evaluation.d1_sense import collect_sense_csv


def campaign(root, *, senses=None, probabilities=None, choice="S1"):
    package, baseline = pack(root, **({"senses": senses} if senses is not None else {}))
    http = session()
    answer = native(choice, probabilities or ["S1", "none_supported", "unclear"])
    if probabilities is not None:
        answer["answers"]["compatibility"]["probabilities"] = probabilities
    http.post.return_value = response(answer)
    saved = root / "campaign"
    collect_sense_csv(package, saved, model="d1-3b", http=http)
    return package, saved, baseline


def test_saved_choice_exports_uncalibrated_top_probability_and_margin(tmp_path):
    from classificator.evaluation.d1_sense_diagnostic import diagnose_sense_csv

    inputs = campaign(tmp_path, probabilities=dict(S1=0.6, none_supported=0.3, unclear=0.1))
    out = tmp_path / "diagnostic"
    diagnose_sense_csv(*inputs, out)
    row = read(out / "occurrences.csv")[0]
    assert float(row["top_probability"]) == pytest.approx(0.6)
    assert float(row["runner_up_probability"]) == pytest.approx(0.3)
    assert float(row["margin"]) == pytest.approx(0.3)
    assert float(row["sense_mass"]) == pytest.approx(0.6)
    assert row["selected_pos_status"] == "match"
    assert row["cohort"] == "150"


def test_selected_second_sense_drives_pos_abstention_without_changing_control(tmp_path):
    from classificator.evaluation.d1_sense_diagnostic import diagnose_sense_csv

    inputs = campaign(
        tmp_path,
        senses=[sense(), sense("adjectiv")],
        probabilities=dict(S1=0.1, S2=0.7, none_supported=0.1, unclear=0.1),
        choice="S2",
    )
    out = tmp_path / "diagnostic"
    report = diagnose_sense_csv(*inputs, out)
    occurrence = read(out / "occurrences.csv")[0]
    assert occurrence["selected_sense_index"] == "1"
    assert occurrence["selected_pos_status"] == "mismatch"
    context = read(out / "contexts.csv")[0]
    assert context["control_prediction"] == "compatible"
    assert context["pos_mismatch_prediction"] == "unclear"
    assert context["probability_lt_0_5_prediction"] == "compatible"
    arm = report["cohorts"]["150"]["arms"]["pos_mismatch"]
    assert arm["initial_accepted"] == 1
    assert arm["eligible_lost"] == 1
    assert arm["rejected_removed"] == 0
    assert report["cohorts"]["50"]["arms"]["pos_mismatch"]["retained_precision"] is None


def test_exact_probability_and_margin_thresholds_remain_accepted(tmp_path):
    from classificator.evaluation.d1_sense_diagnostic import diagnose_sense_csv

    inputs = campaign(tmp_path, probabilities=dict(S1=0.5, none_supported=0.4, unclear=0.1))
    out = tmp_path / "diagnostic"
    diagnose_sense_csv(*inputs, out)
    row = read(out / "contexts.csv")[0]
    assert row["probability_lt_0_5_prediction"] == "compatible"
    assert row["margin_lt_0_1_prediction"] == "compatible"
    assert row["probability_bin"] == "[0.5,0.75)"
    assert row["margin_bin"] == "[0.1,0.2)"


def test_diagnostic_preserves_observed_pos_for_the_same_selected_occurrence(tmp_path):
    from classificator.evaluation.d1_sense_diagnostic import diagnose_sense_csv

    inputs = campaign(tmp_path, senses=[sense("adjectiv")])
    out = tmp_path / "diagnostic"
    diagnose_sense_csv(*inputs, out)
    row = read(out / "occurrences.csv")[0]
    assert row["observed_pos"] == "NOUN"
    assert row["observed_category"] == "noun"
    assert row["selected_pos"] == "adjectiv"
    assert row["selected_pos_status"] == "mismatch"


@pytest.mark.parametrize("kind", ["automatic", "tie"])
def test_missing_and_tied_probabilities_do_not_fabricate_confidence_or_acceptance(
    tmp_path, kind, monkeypatch
):
    from classificator.evaluation.d1_sense_diagnostic import diagnose_sense_csv

    inputs = campaign(
        tmp_path,
        senses=[] if kind == "automatic" else None,
        probabilities=None if kind == "automatic" else dict(S1=0.5, none_supported=0.5, unclear=0),
    )

    def forbidden(*args, **kwargs):
        raise AssertionError("No HTTP during offline diagnostic")

    monkeypatch.setattr("requests.sessions.Session.request", forbidden)
    out = tmp_path / "diagnostic"
    report = diagnose_sense_csv(*inputs, out)
    row = read(out / "occurrences.csv")[0]
    assert row["choice"] == "unclear"
    assert row["selected_pos_status"] == "not_selected"
    if kind == "automatic":
        assert row["top_probability"] == row["margin"] == row["sense_mass"] == ""
        assert row["probability_bin"] == "no_inference"
        assert report["automatic_unclear"] == 1
    else:
        assert float(row["top_probability"]) == 0.5
        assert float(row["decoded_choice_probability"]) == 0
        assert float(row["margin"]) == 0
    assert all(arm["initial_accepted"] == 0 for arm in report["cohorts"]["150"]["arms"].values())


@pytest.mark.parametrize("changed", ["prediction", "receipt", "source"])
def test_changed_provenance_fails_without_publishing_diagnostics(tmp_path, changed):
    from classificator.evaluation.d1_sense_diagnostic import diagnose_sense_csv

    inputs = campaign(tmp_path)
    package, saved, baseline = inputs
    if changed == "prediction":
        p = saved / "predictions.csv"
        p.write_text(p.read_text().replace("compatible", "incompatible"))
    elif changed == "receipt":
        p = next((saved / "records").glob("*.json"))
        value = json.loads(p.read_text())
        value["state"]["word"] = "foreign"
        p.write_text(json.dumps(value))
    else:
        p = package / "links.csv"
        p.write_text(p.read_text().replace("match", "mismatch"))
    with pytest.raises(ValueError):
        diagnose_sense_csv(*inputs, tmp_path / "diagnostic")
    assert not (tmp_path / "diagnostic").exists()


def test_multiple_occurrences_have_one_context_cost_and_union_does_not_double_count(tmp_path):
    from classificator.evaluation.d1_sense_diagnostic import diagnose_sense_csv
    from tests.test_occurrence_evidence import fixture, ro_detector
    from tests.test_exact_form import write_csv
    from classificator.evaluation.occurrence_evidence import build_occurrence_evidence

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
    http = session()
    a = native("S1", ["S1", "S2", "none_supported", "unclear"])
    b = native("S2", ["S1", "S2", "none_supported", "unclear"])
    a["answers"]["compatibility"]["probabilities"] = dict(
        S1=0.7, S2=0.1, none_supported=0.1, unclear=0.1
    )
    b["answers"]["compatibility"]["probabilities"] = dict(
        S1=0.2, S2=0.4, none_supported=0.35, unclear=0.05
    )
    http.post.side_effect = [response(a), response(b)]
    saved = tmp_path / "saved"
    collect_sense_csv(package, saved, model="d1-3b", http=http)
    out = tmp_path / "diagnostic"
    report = diagnose_sense_csv(package, saved, base, out)
    rows = read(out / "contexts.csv")
    assert len(rows) == 1
    assert float(rows[0]["min_top_probability"]) == 0.4
    assert float(rows[0]["min_margin"]) == 0.05
    assert rows[0]["selected_pos_mismatches"] == "1"
    arm = report["cohorts"]["150"]["arms"]["any_signal"]
    assert arm["initial_accepted"] == arm["eligible_lost"] == 1
    assert arm["retained_accepted"] == 0


def test_repeated_offline_diagnostic_is_identical_and_cannot_overwrite(tmp_path):
    from classificator.evaluation.d1_sense_diagnostic import diagnose_sense_csv

    inputs = campaign(tmp_path)
    diagnose_sense_csv(*inputs, tmp_path / "a")
    diagnose_sense_csv(*inputs, tmp_path / "b")
    for name in ["occurrences.csv", "contexts.csv", "report.json", "policy.json"]:
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()
    with pytest.raises(FileExistsError):
        diagnose_sense_csv(*inputs, tmp_path / "a")


@pytest.mark.parametrize(
    "probabilities,senses,expected",
    [
        (
            dict(S1=0.25, S2=0.25, none_supported=0.25, unclear=0.25),
            [sense(), sense("adjectiv")],
            "[0.25,0.5)",
        ),
        (dict(S1=0.75, none_supported=0.15, unclear=0.1), [sense()], "[0.75,1]"),
    ],
)
def test_descriptive_probability_bins_use_left_inclusive_boundaries(
    tmp_path, probabilities, senses, expected
):
    from classificator.evaluation.d1_sense_diagnostic import diagnose_sense_csv

    inputs = campaign(tmp_path, senses=senses, probabilities=probabilities)
    out = tmp_path / "diagnostic"
    diagnose_sense_csv(*inputs, out)
    assert read(out / "occurrences.csv")[0]["probability_bin"] == expected


def test_uncertain_pos_does_not_become_a_mismatch_veto(tmp_path):
    from classificator.evaluation.d1_sense_diagnostic import diagnose_sense_csv

    inputs = campaign(tmp_path, senses=[sense("categorie necunoscută")])
    out = tmp_path / "diagnostic"
    diagnose_sense_csv(*inputs, out)
    assert read(out / "occurrences.csv")[0]["selected_pos_status"] == "unclear"
    assert read(out / "contexts.csv")[0]["pos_mismatch_prediction"] == "compatible"


def test_offline_cli_verifies_runtime_receipts_before_diagnosing(tmp_path):
    from scripts.diagnose_d1_sense import diagnose
    from tests.test_d1_sense import runtime_fixture

    run = runtime_fixture(tmp_path)
    result = diagnose(run, tmp_path / "diagnostic")
    assert result["native_occurrences"] == 1
    assert (
        json.loads((tmp_path / "diagnostic/run-verification.json").read_text())["status"] == "PASS"
    )
