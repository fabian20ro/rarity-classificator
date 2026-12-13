"""Label-free unit and counterfactual diagnostics; no production scores."""

from decimal import Decimal
from pathlib import Path

from ..scoring.d1 import D1Scorer
from .campaign import run_campaign
from .dataset import _sha256
from .d1_usage import usage_inputs


PROFILES = (
    "observed",
    "frequency_low",
    "mid",
    "frequency_high",
    "dispersion_low",
    "dispersion_high",
)
REPRESENTATIONS = ("raw", "ppm")


def numeric_inputs(vocabulary_csv, package_dir, arm):
    """Frozen vocabulary/package -> isolated evidence projection for one case."""
    profile, representation = arm.rsplit("_", 1)
    if profile not in PROFILES or representation not in REPRESENTATIONS:
        raise ValueError("Unknown numeric diagnostic case")
    items, evidence = usage_inputs(vocabulary_csv, package_dir, "B")
    if profile != "observed":
        ppm = {
            "frequency_low": 1,
            "mid": 10,
            "frequency_high": 100,
            "dispersion_low": 10,
            "dispersion_high": 10,
        }[profile]
        docs, hosts = {"dispersion_low": (1, 1), "dispersion_high": (1000, 100)}.get(
            profile, (100, 10)
        )
        for value in evidence.values():
            value["usage"] = dict(
                wordfreq=dict(frequency=ppm / 1_000_000, status="observed"),
                fineweb=dict(
                    count=ppm * 100,
                    document_count=docs,
                    host_count=hosts,
                    token_total=100_000_000,
                    frequency=ppm / 1_000_000,
                    status="observed",
                ),
                corola=dict(
                    count=ppm * 500,
                    token_total=500_000_000,
                    frequency=ppm / 1_000_000,
                    status="observed",
                    document_count=None,
                    context_status="not_available",
                ),
                scenario=dict(
                    kind="hypothetical",
                    assumptions="Utilizări valide ale formei exacte, grafie/POS/sens corecte, text românesc coerent; calitate și perioadă constante. Date sintetice, nu observații despre corpusurile reale.",
                ),
            )
    if representation == "ppm":
        for value in evidence.values():
            for source in ["wordfreq", "fineweb", "corola"]:
                data = value["usage"][source]
                frequency = data.pop("frequency")
                data["occurrences_per_million"] = (
                    None if frequency is None else float(Decimal(str(frequency)) * 1_000_000)
                )
    return items, evidence


def collect_d1_numeric_csv(
    vocabulary_csv,
    package_dir,
    output_dir,
    *,
    arm,
    model,
    question,
    base_url="http://127.0.0.1:1234",
    http=None,
    runtime=None,
    retry_failed=False,
):
    items, evidence = numeric_inputs(vocabulary_csv, package_dir, arm)
    scorer = D1Scorer(
        model=model, question=question, evidence=evidence, base_url=base_url, http=http
    )
    config = dict(
        model=model,
        base_url=base_url,
        question=question,
        arm=arm,
        decoder="lower-median-strict-survival-gt-0.5-v1",
        runtime=runtime or {},
        vocabulary_sha256=_sha256(Path(vocabulary_csv)),
        package_manifest_sha256=_sha256(Path(package_dir) / "manifest.json"),
        collector_sha256=_sha256(Path(__file__)),
        stop_on_failure=True,
    )
    return run_campaign(
        items, scorer, output_dir, config=config, retry_failed=retry_failed, stop_on_failure=True
    )


def analyze_numeric_csv(distributions_csv, sample_csv, output_dir):
    """Complete fixed diagnostic grid -> distributional monotonicity, without labels."""
    import json
    import math
    from tempfile import TemporaryDirectory
    from .dataset import _read_csv, _write_csv
    from .judge_comparison import _indexed

    distributions_csv, sample_csv, output_dir = map(
        Path, [distributions_csv, sample_csv, output_dir]
    )
    if output_dir.exists():
        raise FileExistsError(output_dir)
    hashes = {str(p.resolve()): _sha256(p) for p in [distributions_csv, sample_csv]}
    samples = _indexed(sample_csv, {"word", "cohort"})
    fields = {
        "word_id",
        "word",
        "cohort",
        "profile",
        "representation",
        "level",
        *[f"p_L{k}" for k in range(1, 6)],
    }
    grid = {}
    for row in _read_csv(distributions_csv, fields):
        if set(row) - fields - {"input_tokens"}:
            raise ValueError("Only diagnostic distributions permitted")
        wid = row["word_id"]
        key = (wid, row["profile"], row["representation"])
        if (
            wid not in samples
            or row["word"] != samples[wid]["word"]
            or row["cohort"] != samples[wid]["cohort"]
            or key in grid
        ):
            raise ValueError("Diagnostic identity/duplicate mismatch")
        p = [float(row[f"p_L{k}"]) for k in range(1, 6)]
        if any(not math.isfinite(x) or x < 0 or x > 1 for x in p) or not math.isclose(
            sum(p), 1, abs_tol=1e-6
        ):
            raise ValueError("Invalid probability distribution")
        level = 1 + sum(sum(p[k:]) > 0.5 for k in range(1, 5))
        if row["level"] != str(level):
            raise ValueError("Native median mismatch")
        grid[key] = dict(
            p=p,
            level=level,
            cdf=[sum(p[:k]) for k in range(1, 5)],
            mean=sum(k * x for k, x in enumerate(p, 1)),
        )
    expected = {
        (wid, profile, rep) for wid in samples for profile in PROFILES for rep in REPRESENTATIONS
    }
    if set(grid) != expected:
        raise ValueError("Incomplete diagnostic grid")
    tol = 1e-6
    material = 0.01
    axes = dict(
        frequency=["frequency_low", "mid", "frequency_high"],
        dispersion=["dispersion_low", "mid", "dispersion_high"],
    )
    pairs = []
    same_info = []
    for wid, sample in samples.items():
        for rep in REPRESENTATIONS:
            for axis, profiles in axes.items():
                for a, b, kind in [
                    (profiles[0], profiles[1], "adjacent"),
                    (profiles[1], profiles[2], "adjacent"),
                    (profiles[0], profiles[2], "endpoint"),
                ]:
                    low, high = grid[wid, a, rep], grid[wid, b, rep]
                    delta = [h - l for l, h in zip(low["cdf"], high["cdf"])]
                    tvd = sum(abs(h - l) for l, h in zip(low["p"], high["p"])) / 2
                    pairs.append(
                        dict(
                            word_id=wid,
                            word=sample["word"],
                            cohort=sample["cohort"],
                            representation=rep,
                            axis=axis,
                            kind=kind,
                            from_profile=a,
                            to_profile=b,
                            delta_mean=high["mean"] - low["mean"],
                            median_change=high["level"] - low["level"],
                            max_cdf_decrease=max(0, -min(delta)),
                            cdf_crossing=min(delta) < -tol and max(delta) > tol,
                            cdf_violation=min(delta) < -tol,
                            material_violation=min(delta) < -material,
                            strict_monotonic=min(delta) >= -tol and max(delta) > tol,
                            flat=tvd <= tol,
                            total_variation=tvd,
                            **{f"cdf_delta_L{k}": v for k, v in enumerate(delta, 1)},
                        )
                    )
        a, b = grid[wid, "observed", "raw"], grid[wid, "observed", "ppm"]
        same_info.append(
            dict(
                word_id=wid,
                word=sample["word"],
                cohort=sample["cohort"],
                raw_level=a["level"],
                ppm_level=b["level"],
                raw_mean=a["mean"],
                ppm_mean=b["mean"],
                delta_mean=b["mean"] - a["mean"],
                total_variation=sum(abs(x - y) for x, y in zip(a["p"], b["p"])) / 2,
            )
        )
    summary = {}
    for rep in REPRESENTATIONS:
        summary[rep] = {}
        for axis in axes:
            adjacent = [
                r
                for r in pairs
                if r["representation"] == rep and r["axis"] == axis and r["kind"] == "adjacent"
            ]
            ends = [
                r
                for r in pairs
                if r["representation"] == rep and r["axis"] == axis and r["kind"] == "endpoint"
            ]
            summary[rep][axis] = dict(
                forms=len(ends),
                adjacent_pairs=len(adjacent),
                cdf_violations=sum(r["cdf_violation"] for r in adjacent),
                material_cdf_violations=sum(r["material_violation"] for r in adjacent),
                median_reversals=sum(r["median_change"] > 0 for r in adjacent),
                cdf_crossings=sum(r["cdf_crossing"] for r in adjacent),
                flat_pairs=sum(r["flat"] for r in adjacent),
                strict_monotonic_pairs=sum(r["strict_monotonic"] for r in adjacent),
                responsive_forms=sum(r["delta_mean"] <= -0.1 for r in ends),
                endpoint_mean_change=sum(r["delta_mean"] for r in ends) / len(ends),
            )
    checks = {}
    for axis in axes:
        ppm, raw = summary["ppm"][axis], summary["raw"][axis]
        checks[axis + ":no_median_reversals"] = ppm["median_reversals"] == 0
        checks[axis + ":no_material_cdf_violation"] = ppm["material_cdf_violations"] == 0
        checks[axis + ":responsive_half"] = ppm["responsive_forms"] >= math.ceil(len(samples) / 2)
        checks[axis + ":not_worse_than_raw"] = (
            ppm["material_cdf_violations"] <= raw["material_cdf_violations"]
        )
    report = dict(
        forms=len(samples),
        calls=len(grid),
        numerical_tolerance=tol,
        material_cdf_tolerance=material,
        axes=summary,
        same_information=dict(
            level_changes=sum(r["raw_level"] != r["ppm_level"] for r in same_info),
            mean_level_change=sum(r["delta_mean"] for r in same_info) / len(same_info),
        ),
        gate=dict(passes=all(checks.values()), checks=checks, automatic_promotion=False),
        limitations=[
            "Behavioral synthetic diagnostic, not accuracy; no human labels read",
            "Weak monotonicity with flat predictions is not useful sensitivity",
            "Same-information unit changes do not establish which output is correct",
            "No population confidence or calibrated correctness probability",
        ],
    )
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output_dir.parent, prefix=".numeric-report-") as temporary:
        staged = Path(temporary) / "report"
        staged.mkdir()
        profile_metrics = [
            dict(
                word_id=wid,
                word=samples[wid]["word"],
                cohort=samples[wid]["cohort"],
                profile=profile,
                representation=rep,
                level=value["level"],
                expected_level=value["mean"],
                p_le2=sum(value["p"][:2]),
                p_ge4=sum(value["p"][3:]),
                p5=value["p"][4],
            )
            for (wid, profile, rep), value in grid.items()
        ]
        _write_csv(staged / "profile-metrics.csv", list(profile_metrics[0]), profile_metrics)
        _write_csv(staged / "pairs.csv", list(pairs[0]), pairs)
        _write_csv(staged / "same-information.csv", list(same_info[0]), same_info)
        (staged / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        if any(_sha256(Path(p)) != digest for p, digest in hashes.items()):
            raise ValueError("Inputs changed during analysis")
        (staged / "manifest.json").write_text(
            json.dumps(
                dict(
                    inputs=hashes,
                    implementation_sha256=_sha256(Path(__file__)),
                    artifacts={p.name: _sha256(p) for p in staged.iterdir()},
                ),
                indent=2,
            )
            + "\n"
        )
        staged.rename(output_dir)
    return report


def select_numeric_sample(evidence_csv, sample_csv):
    """Select twelve fixed frequency-stratified identities; never read reference labels."""
    import hashlib
    import math
    from .judge_comparison import _indexed
    from .dataset import _write_csv

    sample_csv = Path(sample_csv)
    if sample_csv.exists():
        raise FileExistsError(sample_csv)
    table = _indexed(
        Path(evidence_csv), {"word", "cohort", "wordfreq_frequency", "wordfreq_status"}
    )
    if any(
        r["cohort"] not in {"150", "50"} or r["wordfreq_status"] not in {"observed", "censored"}
        for r in table.values()
    ):
        raise ValueError("Invalid sampling strata")
    for row in table.values():
        value = row["wordfreq_frequency"]
        if row["wordfreq_status"] == "censored":
            if value:
                raise ValueError("Censored frequency must be absent")
        elif not value or not math.isfinite(float(value)) or not 0 < float(value) <= 1:
            raise ValueError("Invalid observed frequency")
    selected = []
    for cohort in ["150", "50"]:
        observed = sorted(
            (
                r
                for r in table.values()
                if r["cohort"] == cohort and r["wordfreq_status"] == "observed"
            ),
            key=lambda r: (float(r["wordfreq_frequency"]), int(r["word_id"])),
        )
        missing = sorted(
            (
                r
                for r in table.values()
                if r["cohort"] == cohort and r["wordfreq_status"] == "censored"
            ),
            key=lambda r: hashlib.sha256(("d1-numeric-v1:" + r["word_id"]).encode()).hexdigest(),
        )
        if len(observed) < 3 or len(missing) < 3:
            raise ValueError("Need three forms per cohort/frequency stratum")
        for r in [observed[0], observed[(len(observed) - 1) // 2], observed[-1], *missing[:3]]:
            selected.append(
                dict(
                    word_id=r["word_id"],
                    word=r["word"],
                    cohort=cohort,
                    stratum=r["wordfreq_status"],
                )
            )
    _write_csv(sample_csv, list(selected[0]), selected)
    return selected
