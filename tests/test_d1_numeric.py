import json
import pytest

from classificator.evaluation.d1_numeric import collect_d1_numeric_csv
from tests.test_d1_usage import fixture, session
from tests.test_d1_score_mode import QUESTION


def collect(root, arm):
    vocab, pack = fixture(root)
    collect_d1_numeric_csv(
        vocab, pack, root / "out", arm=arm, model="d1-3b", question=QUESTION, http=session()
    )
    return [
        json.loads((root / "out/records" / f"{i}.json").read_text())["request"]["state"]["evidence"]
        for i in [1, 2]
    ]


def test_ppm_changes_only_units_and_preserves_missing_frequency(tmp_path):
    rawroot = tmp_path / "raw"
    ppmroot = tmp_path / "ppm"
    rawroot.mkdir()
    ppmroot.mkdir()
    raw = collect(rawroot, "observed_raw")
    ppm = collect(ppmroot, "observed_ppm")
    assert ppm[0]["usage"]["wordfreq"] == dict(occurrences_per_million=None, status="censored")
    assert ppm[1]["usage"]["wordfreq"] == dict(occurrences_per_million=100.0, status="observed")
    assert ppm[0]["usage"]["fineweb"]["occurrences_per_million"] == 0.0
    for a, b in zip(raw, ppm):
        assert {k: v for k, v in a.items() if k != "usage"} == {
            k: v for k, v in b.items() if k != "usage"
        }
        for source in ["wordfreq", "fineweb", "corola"]:
            assert {k: v for k, v in a["usage"][source].items() if k != "frequency"} == {
                k: v for k, v in b["usage"][source].items() if k != "occurrences_per_million"
            }


def test_counterfactuals_separate_frequency_from_dispersion_and_mark_hypotheses(tmp_path):
    states = {}
    for profile in ["frequency_low", "mid", "frequency_high", "dispersion_low", "dispersion_high"]:
        folder = tmp_path / profile
        folder.mkdir()
        states[profile] = collect(folder, profile + "_ppm")[0]
    assert [
        states[p]["usage"]["fineweb"]["occurrences_per_million"]
        for p in ["frequency_low", "mid", "frequency_high"]
    ] == [1.0, 10.0, 100.0]
    assert [
        states[p]["usage"]["fineweb"]["count"] for p in ["frequency_low", "mid", "frequency_high"]
    ] == [100, 1000, 10000]
    assert [
        states[p]["usage"]["corola"]["count"] for p in ["frequency_low", "mid", "frequency_high"]
    ] == [500, 5000, 50000]
    for p in ["frequency_low", "mid", "frequency_high"]:
        assert states[p]["usage"]["fineweb"]["document_count"] == 100
        assert states[p]["usage"]["fineweb"]["host_count"] == 10
    assert [
        states[p]["usage"]["fineweb"]["document_count"]
        for p in ["dispersion_low", "mid", "dispersion_high"]
    ] == [1, 100, 1000]
    assert [
        states[p]["usage"]["fineweb"]["host_count"]
        for p in ["dispersion_low", "mid", "dispersion_high"]
    ] == [1, 10, 100]
    for p in ["dispersion_low", "mid", "dispersion_high"]:
        assert states[p]["usage"]["fineweb"]["count"] == 1000
        assert states[p]["usage"]["wordfreq"] == dict(
            occurrences_per_million=10.0, status="observed"
        )
        assert states[p]["usage"]["corola"]["document_count"] is None
    for value in states.values():
        assert value["usage"]["scenario"]["kind"] == "hypothetical"
        assert not any(
            p in json.dumps(value)
            for p in ["frequency_low", "frequency_high", "dispersion_low", "dispersion_high"]
        )
        assert {k: v for k, v in value.items() if k != "usage"} == {
            k: v for k, v in states["mid"].items() if k != "usage"
        }


def test_monotonicity_detects_crossing_despite_improved_mean_and_same_median(tmp_path):
    from classificator.evaluation.d1_numeric import analyze_numeric_csv
    from tests.test_exact_form import write_csv

    sample = tmp_path / "sample.csv"
    write_csv(sample, [dict(word_id=1, word="ata", cohort="150")])
    data = []
    for representation in ["raw", "ppm"]:
        for profile in [
            "observed",
            "frequency_low",
            "mid",
            "frequency_high",
            "dispersion_low",
            "dispersion_high",
        ]:
            probabilities = (
                [0, 0.4, 0.2, 0.4, 0] if profile == "frequency_low" else [0.1, 0.2, 0.5, 0.2, 0]
            )
            data.append(
                dict(
                    word_id=1,
                    word="ata",
                    cohort="150",
                    profile=profile,
                    representation=representation,
                    level=3,
                    **{f"p_L{k + 1}": v for k, v in enumerate(probabilities)},
                )
            )
    write_csv(tmp_path / "distributions.csv", data)
    report = analyze_numeric_csv(tmp_path / "distributions.csv", sample, tmp_path / "report")
    freq = report["axes"]["ppm"]["frequency"]
    assert freq["material_cdf_violations"] == 1
    assert freq["median_reversals"] == 0
    assert freq["cdf_crossings"] == 1
    assert freq["endpoint_mean_change"] == pytest.approx(-0.2)
    assert report["gate"]["passes"] is False


def test_flat_distributions_are_not_useful_monotonic_sensitivity(tmp_path):
    from classificator.evaluation.d1_numeric import analyze_numeric_csv
    from tests.test_exact_form import write_csv

    sample = tmp_path / "sample.csv"
    write_csv(sample, [dict(word_id=1, word="ata", cohort="150")])
    data = [
        dict(
            word_id=1,
            word="ata",
            cohort="150",
            profile=p,
            representation=r,
            level=3,
            p_L1=0,
            p_L2=0,
            p_L3=1,
            p_L4=0,
            p_L5=0,
        )
        for p in [
            "observed",
            "frequency_low",
            "mid",
            "frequency_high",
            "dispersion_low",
            "dispersion_high",
        ]
        for r in ["raw", "ppm"]
    ]
    write_csv(tmp_path / "d.csv", data)
    report = analyze_numeric_csv(tmp_path / "d.csv", sample, tmp_path / "out")
    assert report["axes"]["ppm"]["frequency"]["material_cdf_violations"] == 0
    assert report["axes"]["ppm"]["frequency"]["flat_pairs"] == 2
    assert report["axes"]["ppm"]["frequency"]["responsive_forms"] == 0
    assert report["gate"]["passes"] is False


def test_sample_uses_frequency_quantiles_and_seeded_missingness_not_scores(tmp_path):
    from classificator.evaluation.d1_numeric import select_numeric_sample
    from tests.test_exact_form import write_csv
    from tests.test_chat_judge import read

    data = []
    for cohort, start in [("150", 1), ("50", 11)]:
        for offset in range(6):
            data.append(
                dict(
                    word_id=start + offset,
                    word=f"form{start + offset}",
                    cohort=cohort,
                    wordfreq_frequency=["0.000001", "0.00001", "0.0001", "", "", ""][offset],
                    wordfreq_status="observed" if offset < 3 else "censored",
                )
            )
    write_csv(tmp_path / "e.csv", list(reversed(data)))
    select_numeric_sample(tmp_path / "e.csv", tmp_path / "sample.csv")
    rows = read(tmp_path / "sample.csv")
    assert len(rows) == 12
    assert [r["word_id"] for r in rows if r["stratum"] == "observed"] == [
        "1",
        "2",
        "3",
        "11",
        "12",
        "13",
    ]
    assert set(rows[0]) == {"word_id", "word", "cohort", "stratum"}
    write_csv(tmp_path / "e.csv", data[:-1])
    with pytest.raises(ValueError):
        select_numeric_sample(tmp_path / "e.csv", tmp_path / "short.csv")
    assert not (tmp_path / "short.csv").exists()


def diagnostic_rows():
    levels = {
        "observed": 3,
        "frequency_low": 4,
        "mid": 3,
        "frequency_high": 2,
        "dispersion_low": 4,
        "dispersion_high": 2,
    }
    return [
        dict(
            word_id=1,
            word="ata",
            cohort="150",
            profile=p,
            representation=r,
            level=level,
            **{f"p_L{k}": int(k == level) for k in range(1, 6)},
        )
        for p, level in levels.items()
        for r in ["raw", "ppm"]
    ]


def test_strict_stochastic_improvement_passes_and_replays_identically(tmp_path):
    from classificator.evaluation.d1_numeric import analyze_numeric_csv
    from tests.test_exact_form import write_csv

    write_csv(tmp_path / "s.csv", [dict(word_id=1, word="ata", cohort="150")])
    write_csv(tmp_path / "d.csv", diagnostic_rows())
    report = analyze_numeric_csv(tmp_path / "d.csv", tmp_path / "s.csv", tmp_path / "out")
    assert report["gate"]["passes"] is True
    assert report["axes"]["ppm"]["frequency"]["strict_monotonic_pairs"] == 2
    assert report["axes"]["ppm"]["frequency"]["endpoint_mean_change"] == -2
    analyze_numeric_csv(tmp_path / "d.csv", tmp_path / "s.csv", tmp_path / "replay")
    for name in ["pairs.csv", "same-information.csv", "report.json", "manifest.json"]:
        assert (tmp_path / "out" / name).read_bytes() == (tmp_path / "replay" / name).read_bytes()


@pytest.mark.parametrize("defect", ["missing", "duplicate", "probability", "median", "identity"])
def test_incomplete_or_invalid_distributions_never_produce_report(tmp_path, defect):
    from classificator.evaluation.d1_numeric import analyze_numeric_csv
    from tests.test_exact_form import write_csv

    data = diagnostic_rows()
    if defect == "missing":
        data.pop()
    if defect == "duplicate":
        data.append(data[0])
    if defect == "probability":
        data[0]["p_L1"] = "nan"
    if defect == "median":
        data[0]["level"] = 5
    if defect == "identity":
        data[0]["word"] = "ață"
    write_csv(tmp_path / "s.csv", [dict(word_id=1, word="ata", cohort="150")])
    write_csv(tmp_path / "d.csv", data)
    with pytest.raises(ValueError):
        analyze_numeric_csv(tmp_path / "d.csv", tmp_path / "s.csv", tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_numeric_receipts_resume_without_repeating_and_pin_profile(tmp_path):
    vocab, pack = fixture(tmp_path)
    http = session()
    kwargs = dict(arm="mid_ppm", model="d1-3b", question=QUESTION, http=http)
    collect_d1_numeric_csv(vocab, pack, tmp_path / "out", **kwargs)
    collect_d1_numeric_csv(vocab, pack, tmp_path / "out", **kwargs)
    assert http.post.call_count == 2
    with pytest.raises(ValueError, match="changed"):
        collect_d1_numeric_csv(
            vocab, pack, tmp_path / "out", **dict(kwargs, arm="frequency_high_ppm")
        )
    assert http.post.call_count == 2


def test_source_mutation_during_csv_read_cannot_be_bound_to_new_hash(tmp_path, monkeypatch):
    from contextlib import contextmanager
    from pathlib import Path
    from classificator.evaluation.d1_numeric import analyze_numeric_csv
    from tests.test_exact_form import write_csv

    write_csv(tmp_path / "s.csv", [dict(word_id=1, word="ata", cohort="150")])
    write_csv(tmp_path / "d.csv", diagnostic_rows())
    original = Path.open
    changed = False

    @contextmanager
    def mutating_open(path, *args, **kwargs):
        nonlocal changed
        mode = args[0] if args else kwargs.get("mode", "r")
        with original(path, *args, **kwargs) as stream:
            yield stream
        if path == tmp_path / "d.csv" and mode == "r" and not changed:
            changed = True
            with original(path, "a") as stream:
                stream.write("\n")

    monkeypatch.setattr(Path, "open", mutating_open)
    with pytest.raises(ValueError, match="changed"):
        analyze_numeric_csv(tmp_path / "d.csv", tmp_path / "s.csv", tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_report_exposes_tail_probabilities_without_claiming_accuracy(tmp_path):
    from classificator.evaluation.d1_numeric import analyze_numeric_csv
    from tests.test_exact_form import write_csv
    from tests.test_chat_judge import read

    write_csv(tmp_path / "s.csv", [dict(word_id=1, word="ata", cohort="150")])
    write_csv(tmp_path / "d.csv", diagnostic_rows())
    analyze_numeric_csv(tmp_path / "d.csv", tmp_path / "s.csv", tmp_path / "out")
    rows = read(tmp_path / "out/profile-metrics.csv")
    low = next(r for r in rows if r["profile"] == "frequency_low" and r["representation"] == "ppm")
    high = next(
        r for r in rows if r["profile"] == "frequency_high" and r["representation"] == "ppm"
    )
    assert float(low["p_ge4"]) == 1 and float(low["p_le2"]) == 0 and float(low["p5"]) == 0
    assert float(high["p_ge4"]) == 0 and float(high["p_le2"]) == 1
