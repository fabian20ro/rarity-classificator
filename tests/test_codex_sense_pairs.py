import json
import pytest
from tests.test_d1_sense import pack
from tests.test_occurrence_evidence import sense
from tests.test_codex_judge import native
from tests.test_usage_evidence import read


def test_csv_pairs_blind_sequential_resumable_native_receipts(tmp_path):
    from classificator.evaluation.codex_sense_pairs import collect_pairs_csv
    from classificator.evaluation.d1_sense_pairs import pair_inputs

    package, _ = pack(tmp_path, senses=[sense(), sense("adjectiv")])
    rows, _, _ = pair_inputs(package)
    frozen = tmp_path / "frozen.json"
    frozen.write_text(json.dumps(rows))
    seen = []

    def execute(request):
        seen.append(request)
        assert set(request["input"]) == {"state", "question"}
        assert "AUDIT_SECRET" not in json.dumps(request)
        assert request["model"] == "gpt-6-luna"
        assert request["reasoning_effort"] == "low"
        return native({"label": "supported"}, str(len(seen)))

    out = tmp_path / "out"
    result = collect_pairs_csv(package, frozen, out, executor=execute, runtime={})
    assert len(seen) == len(result) == 2
    assert [r["prediction"] for r in read(out / "predictions.csv")] == ["supported"] * 2
    assert collect_pairs_csv(package, frozen, out, executor=execute, runtime={}) == result
    assert len(seen) == 2


@pytest.mark.parametrize("damage", ["order", "audit", "duplicate"])
def test_frozen_input_change_fails_before_execution(tmp_path, damage):
    from classificator.evaluation.codex_sense_pairs import collect_pairs_csv
    from classificator.evaluation.d1_sense_pairs import pair_inputs

    package, _ = pack(tmp_path)
    rows, _, _ = pair_inputs(package)
    if damage == "order":
        rows[0]["question"]["criteria"] = dict(
            reversed(list(rows[0]["question"]["criteria"].items()))
        )
    elif damage == "audit":
        rows[0]["state"]["audit"] = "secret"
    else:
        rows.append(rows[0])
    frozen = tmp_path / "frozen.json"
    frozen.write_text(json.dumps(rows))
    with pytest.raises(ValueError, match="Frozen"):
        collect_pairs_csv(
            package, frozen, tmp_path / "out", executor=lambda _: pytest.fail("called"), runtime={}
        )


@pytest.mark.parametrize(
    "result",
    [
        native({"label": "eligible"}),
        native({"label": "supported", "level": 5}),
        dict(returncode=0, stdout="", stderr="warning"),
    ],
)
def test_invalid_receipt_stops_and_never_retries(tmp_path, result):
    from classificator.evaluation.codex_sense_pairs import collect_pairs_csv
    from classificator.evaluation.d1_sense_pairs import pair_inputs

    package, _ = pack(tmp_path, senses=[sense(), sense("adjectiv")])
    rows, _, _ = pair_inputs(package)
    frozen = tmp_path / "frozen.json"
    frozen.write_text(json.dumps(rows))
    seen = []

    def execute(request):
        seen.append(request)
        return result

    for _ in range(2):
        with pytest.raises((ValueError, RuntimeError)):
            collect_pairs_csv(package, frozen, tmp_path / "out", executor=execute, runtime={})
    assert len(seen) == 1


def test_resume_detects_criterion_reordering_and_reused_session(tmp_path):
    from classificator.evaluation.codex_sense_pairs import collect_pairs_csv
    from classificator.evaluation.d1_sense_pairs import pair_inputs

    package, _ = pack(tmp_path, senses=[sense(), sense("adjectiv")])
    rows, _, _ = pair_inputs(package)
    frozen = tmp_path / "frozen.json"
    frozen.write_text(json.dumps(rows))
    with pytest.raises(ValueError, match="session"):
        collect_pairs_csv(
            package,
            frozen,
            tmp_path / "out",
            executor=lambda _: native({"label": "supported"}),
            runtime={},
        )


@pytest.mark.parametrize("damage", [None, "csv", "extra", "backwards", "nan"])
def test_comparison_aggregates_multiple_senses_against_same_d1_contexts(tmp_path, damage):
    from classificator.evaluation.codex_sense_pairs import collect_pairs_csv
    from classificator.evaluation.codex_sense_comparison import compare_pairs_csv
    from classificator.evaluation.d1_sense_pairs import pair_inputs, collect_pairs_csv as collect_d1
    from classificator.evaluation.d1_sense import collect_sense_csv
    from tests.test_d1_sense import native as d1_native
    from tests.test_d1_usage import session
    from tests.test_d1_scorer import response

    package, baseline = pack(tmp_path, senses=[sense(), sense("adjectiv")])
    rows, _, _ = pair_inputs(package)
    frozen = tmp_path / "frozen.json"
    frozen.write_text(json.dumps(rows))
    http = session()
    http.post.return_value = response(d1_native("S1", ["S1", "S2", "none_supported", "unclear"]))
    collect_sense_csv(package, tmp_path / "choice", model="d1-3b", http=http)
    http.post.return_value = response(
        d1_native("contradicted", ["supported", "contradicted", "unclear"])
    )
    collect_d1(package, tmp_path / "d1", model="d1-3b", http=http)
    count = []

    def execute(request):
        count.append(1)
        return native(
            {"label": "supported" if len(count) == 2 else "contradicted"}, str(len(count))
        )

    collect_pairs_csv(package, frozen, tmp_path / "gpt", executor=execute, runtime={})
    if damage:
        campaign = tmp_path / "gpt"
        receipt_path = next((campaign / "records").glob("*.json"))
        if damage == "csv":
            p = campaign / "predictions.csv"
            p.write_text(p.read_text().replace("supported", "unclear"))
        elif damage == "extra":
            (campaign / "records/extra.json").write_bytes(receipt_path.read_bytes())
        else:
            value = json.loads(receipt_path.read_text())
            value["finished"] = value["started"] - 1 if damage == "backwards" else float("nan")
            receipt_path.write_text(json.dumps(value))
        before = {p: p.read_bytes() for p in campaign.rglob("*") if p.is_file()}
        with pytest.raises(ValueError):
            compare_pairs_csv(
                package,
                frozen,
                campaign,
                tmp_path / "choice",
                tmp_path / "d1",
                baseline,
                tmp_path / "report",
            )
        assert before == {p: p.read_bytes() for p in before}
        assert not (tmp_path / "report").exists()
        return
    report = compare_pairs_csv(
        package,
        frozen,
        tmp_path / "gpt",
        tmp_path / "choice",
        tmp_path / "d1",
        baseline,
        tmp_path / "report",
    )
    context = read(tmp_path / "report/comparison.csv")[0]
    assert context["luna_sense"] == "compatible"
    assert context["normal_sense"] == "incompatible"
    assert report["pairs"] == 2
    assert report["pair_agreement"]["normal"]["agree"] == 1
    assert report["cohorts"]["50"]["luna"]["metrics"]["n"] == 0


@pytest.mark.parametrize("second_occurrence", [False, True])
def test_comparison_retains_automatic_unclear_and_distinct_cohorts(tmp_path, second_occurrence):
    from classificator.evaluation.codex_sense_pairs import collect_pairs_csv
    from classificator.evaluation.codex_sense_comparison import compare_pairs_csv
    from classificator.evaluation.d1_sense_pairs import pair_inputs, collect_pairs_csv as collect_d1
    from classificator.evaluation.d1_sense import collect_sense_csv
    from classificator.evaluation.occurrence_evidence import build_occurrence_evidence
    from tests.test_occurrence_evidence import fixture, bind_sources, ro_detector
    from tests.test_exact_form import write_csv
    from tests.test_d1_sense import native as d1_native
    from tests.test_d1_usage import session
    from tests.test_d1_scorer import response

    ctx, lex, base = fixture(tmp_path, text="formă formă" if second_occurrence else "formă")
    contexts, lexical, controls = map(read, [ctx, lex, base])
    contexts.append(dict(contexts[0], context_id="c2", word_id="2"))
    lexical.append(
        dict(
            lexical[0],
            word_id="2",
            evidence_json=json.dumps(
                dict(coverage="source_bounded_not_exhaustive", valid_pos=["substantiv"], senses=[])
            ),
        )
    )
    controls.append(dict(controls[0], context_id="c2", word_id="2", cohort="50"))
    for row in controls:
        if second_occurrence:
            tokens = json.loads(row["occurrences_json"])
            tokens.append(dict(tokens[0], start=6, end=11))
            row["occurrences_json"] = json.dumps(tokens)
            row["alignment"] = "repeated_same_category"
        row.update(
            spelling_prediction="compatible",
            category_compatibility="compatible",
            sense_prediction="compatible",
        )
    for path, data in [(ctx, contexts), (lex, lexical), (base, controls)]:
        write_csv(path, data)
    bind_sources(ctx, lex, base)
    package = tmp_path / "package"
    build_occurrence_evidence(ctx, lex, base, package, detector=ro_detector, model={})
    rows, _, _ = pair_inputs(package)
    frozen = tmp_path / "frozen.json"
    frozen.write_text(json.dumps(rows))
    http = session()
    http.post.return_value = response(d1_native())
    collect_sense_csv(package, tmp_path / "choice", model="d1-3b", http=http)
    http.post.return_value = response(
        d1_native("supported", ["supported", "contradicted", "unclear"])
    )
    collect_d1(package, tmp_path / "d1", model="d1-3b", http=http)

    def execute(request):
        occurrence = request["input"]["state"]["occurrence"]
        return native(
            {"label": "contradicted" if occurrence["start"] else "supported"},
            str(occurrence["start"]),
        )

    collect_pairs_csv(package, frozen, tmp_path / "gpt", executor=execute, runtime={})
    report = compare_pairs_csv(
        package,
        frozen,
        tmp_path / "gpt",
        tmp_path / "choice",
        tmp_path / "d1",
        base,
        tmp_path / "report",
    )
    assert report["selected_occurrences"] == (4 if second_occurrence else 2)
    assert report["automatic_unclear"] == (2 if second_occurrence else 1)
    assert report["pairs"] == (2 if second_occurrence else 1)
    assert report["without_inference"]["50"]["luna"]["metrics"]["abstentions"] == 1
    assert (
        report["with_inference"]["150"]["luna"]["metrics"]["confusion"]["compatible"][
            "incompatible" if second_occurrence else "compatible"
        ]
        == 1
    )


def luna_campaign(root):
    from classificator.evaluation.codex_sense_pairs import collect_pairs_csv
    from classificator.evaluation.d1_sense_pairs import pair_inputs
    from classificator.evaluation.dataset import _sha256

    package, _ = pack(root, senses=[sense(), sense("adjectiv")])
    rows, _, _ = pair_inputs(package)
    frozen = root / "frozen.json"
    frozen.write_text(json.dumps(rows))
    protocol = root / "protocol.json"
    protocol.write_text(
        json.dumps(
            dict(
                package=str(package),
                frozen=str(frozen),
                inputs={},
                implementation={},
                blind_cwd=str(root / "blind"),
                environment_allowlist=[],
            )
        )
    )
    for name in ("config.json", "protected-inputs.json"):
        (root / name).write_text("{}")
    runtime = {"protocol_sha256": _sha256(protocol)}
    sessions = iter(["first", "second"])
    out = root / "campaign"
    collect_pairs_csv(
        package,
        frozen,
        out,
        runtime=runtime,
        executor=lambda _: native({"label": "supported"}, next(sessions)),
    )
    records = [out / "records" / (r["pair_id"] + ".json") for r in rows if r["variant"] == "normal"]
    return package, frozen, out, runtime, records


@pytest.mark.parametrize("damage", ["missing", "csv", "none"])
def test_offline_cli_preserves_every_campaign_file(tmp_path, damage):
    from scripts.run_codex_sense_pairs import run

    _, _, out, _, records = luna_campaign(tmp_path)
    if damage == "missing":
        records[0].unlink()
    if damage == "csv":
        (out / "predictions.csv").write_text("stale")

    def snapshot():
        return {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in out.rglob("*") if p.is_file()}

    before = snapshot()
    if damage == "none":
        assert len(run(tmp_path, offline=True)) == 2
    else:
        with pytest.raises((ValueError, RuntimeError)):
            run(tmp_path, offline=True)
    assert snapshot() == before


@pytest.mark.parametrize("damage", ["gap", "suffix", "foreign", "backwards", "nan"])
def test_luna_rejects_damaged_history_before_new_session(tmp_path, damage):
    from classificator.evaluation.codex_sense_pairs import collect_pairs_csv

    package, frozen, out, runtime, records = luna_campaign(tmp_path)
    if damage in {"gap", "suffix"}:
        records[int(damage == "suffix")].unlink()
    elif damage == "foreign":
        (out / "records/extra.json").write_text("{}")
    else:
        last = json.loads(records[-1].read_text())
        last["finished"] = 0 if damage == "backwards" else float("nan")
        records[-1].write_text(json.dumps(last))
    with pytest.raises(ValueError):
        collect_pairs_csv(
            package, frozen, out, runtime=runtime, executor=lambda _: pytest.fail("resent")
        )


def test_moved_luna_and_occurrence_manifests_replay_from_the_new_tree(tmp_path):
    from classificator.evaluation.codex_sense_pairs import collect_pairs_csv

    root = tmp_path / "source"
    root.mkdir()
    package, frozen, out, runtime, _ = luna_campaign(root)
    moved = root.rename(tmp_path / "copy")
    result = collect_pairs_csv(
        moved / package.name,
        moved / frozen.name,
        moved / out.name,
        executor=None,
        runtime=runtime,
        offline=True,
    )
    assert len(result) == 2


def test_reentrant_writer_cannot_start_a_second_session(tmp_path):
    from classificator.evaluation.codex_sense_pairs import collect_pairs_csv
    from classificator.lock_manager import acquire_output_lock

    package, frozen, out, runtime, records = luna_campaign(tmp_path)
    (out / "predictions.csv").unlink()
    records[-1].unlink()
    with acquire_output_lock(out / "campaign"):
        with pytest.raises(RuntimeError, match="already writing"):
            collect_pairs_csv(
                package, frozen, out, runtime=runtime, executor=lambda _: pytest.fail("resent")
            )
    seen = []

    def finish(request):
        seen.append(request)
        return native({"label": "unclear"}, "replacement")

    assert len(collect_pairs_csv(package, frozen, out, runtime=runtime, executor=finish)) == 2
    assert len(seen) == 1


def test_receipt_replay_works_without_historical_executable_and_keeps_source_checks(tmp_path):
    from scripts.run_codex_sense_pairs import replay_receipts

    package, frozen, out, _, _ = luna_campaign(tmp_path)
    assert len(replay_receipts(tmp_path)) == 2
    frozen.write_text("[]")
    with pytest.raises(ValueError, match="Frozen"):
        replay_receipts(tmp_path)
