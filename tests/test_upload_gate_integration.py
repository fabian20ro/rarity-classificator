"""Upload must validate actual semantic gates before touching the database."""
from dataclasses import replace
from unittest.mock import MagicMock, patch

import pytest

from classificator.cli import main
from classificator.models import UploadMode, WordLevel
from classificator.run_csv_repository import RunCsvRepository
from classificator.steps.step4_upload import Step4Options, run_step4
from classificator.upload_marker_writer import UploadMarkerWriter
from classificator.word_store import WordStore


@pytest.fixture
def upload_case(tmp_path):
    repo = RunCsvRepository()
    candidate = tmp_path / "candidate.csv"
    reference = tmp_path / "reference.csv"
    anchors = tmp_path / "anchors.txt"
    headers = ["word_id", "word", "final_level"]
    rows = [["1", "om", "1"], ["2", "casă", "2"]]
    repo.write_rows(candidate, headers, rows)
    repo.write_rows(reference, headers, rows)
    anchors.write_text("om\n", encoding="utf-8")
    options = Step4Options(
        final_csv_path=candidate,
        mode=UploadMode.PARTIAL,
        report_path=tmp_path / "report.csv",
        upload_batch_id="gate-regression",
        reference_csv=reference,
        anchor_l1_file=anchors,
    )
    store = MagicMock(spec=WordStore)
    store.fetch_all_word_levels.return_value = [WordLevel(1, 2, "om", "N"), WordLevel(2, 2, "casă", "N")]
    return repo, options, store


@pytest.mark.parametrize("mode", list(UploadMode))
@pytest.mark.parametrize("missing", ["reference_csv", "anchor_l1_file"])
def test_missing_audit_inputs_block_before_any_db_access(upload_case, mode, missing):
    repo, options, store = upload_case
    options = replace(options, mode=mode, **{missing: None})
    with pytest.raises(ValueError, match=missing):
        run_step4(options, repo=repo, word_store=store, marker_writer=UploadMarkerWriter(repo))
    assert not store.mock_calls
    assert not options.report_path.exists()


@pytest.mark.parametrize("threshold", [
    "min_l1_jaccard", "min_anchor_l1_precision", "min_anchor_l1_recall",
])
@pytest.mark.parametrize("invalid", [None, float("nan"), float("inf"), -.1, 1.1])
def test_missing_or_invalid_threshold_blocks_before_db_access(upload_case, threshold, invalid):
    repo, options, store = upload_case
    options = replace(options, **{threshold: invalid})
    with pytest.raises(ValueError, match=threshold):
        run_step4(options, repo=repo, word_store=store, marker_writer=UploadMarkerWriter(repo))
    assert not store.mock_calls


@pytest.mark.parametrize("failed_metric", ["jaccard", "precision", "recall"])
def test_each_real_quality_gate_independently_blocks_upload(upload_case, failed_metric):
    repo, options, store = upload_case
    headers = ["word_id", "word", "final_level"]
    if failed_metric == "jaccard":
        repo.write_rows(options.reference_csv, headers, [["1", "om", "2"], ["2", "casă", "1"]])
    elif failed_metric == "precision":
        repo.write_rows(options.final_csv_path, headers, [["1", "om", "1"], ["2", "casă", "1"]])
        repo.write_rows(options.reference_csv, headers, [["1", "om", "1"], ["2", "casă", "1"]])
    else:
        options.anchor_l1_file.write_text("om\ncasă\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Quality audit failed"):
        run_step4(options, repo=repo, word_store=store, marker_writer=UploadMarkerWriter(repo))
    assert not store.mock_calls
    assert not options.report_path.exists()


def test_passing_real_audit_uploads_and_marks_only_candidate_rows(upload_case):
    repo, options, store = upload_case
    store.fetch_all_word_levels.return_value.append(WordLevel(3, 5))
    run_step4(options, repo=repo, word_store=store, marker_writer=UploadMarkerWriter(repo))
    store.update_rarity_levels_chunked.assert_called_once_with(
        {1: 1}, expected={row.word_id: row for row in store.fetch_all_word_levels.return_value}
    )
    table = repo.read_table(options.final_csv_path)
    rows = [dict(zip(table.headers, record.values)) for record in table.records]
    assert [row["upload_status"] for row in rows] == ["uploaded", "already_matched"]
    assert [row["word_id"] for row in rows] == ["1", "2"]


@pytest.mark.parametrize("command", ["step4-upload", "step4"])
@pytest.mark.parametrize("missing_flag", ["--reference-csv", "--anchor-l1-file"])
def test_upload_cli_requires_both_audit_inputs(upload_case, tmp_path, command, missing_flag):
    _, options, store = upload_case
    args = ["--output-dir", str(tmp_path), command, "--final-csv", str(options.final_csv_path)]
    for flag, value in [("--reference-csv", options.reference_csv), ("--anchor-l1-file", options.anchor_l1_file)]:
        if flag != missing_flag:
            args.extend([flag, str(value)])
    with patch("classificator.cli.WordStore", return_value=store):
        with pytest.raises(SystemExit) as exc:
            main(args)
    assert exc.value.code == 2
    assert not store.mock_calls


@pytest.mark.parametrize("command", ["step4-upload", "step4"])
def test_upload_cli_enforces_default_thresholds(upload_case, tmp_path, command):
    repo, options, store = upload_case
    repo.write_rows(options.reference_csv, ["word_id", "word", "final_level"], [["2", "casă", "1"]])
    with patch("classificator.cli.WordStore", return_value=store):
        with pytest.raises(RuntimeError, match="l1_jaccard"):
            main([
                "--output-dir", str(tmp_path), command,
                "--final-csv", str(options.final_csv_path),
                "--reference-csv", str(options.reference_csv),
                "--anchor-l1-file", str(options.anchor_l1_file),
            ])
    assert not store.mock_calls


@pytest.mark.parametrize("source", ["final_csv_path", "reference_csv"])
@pytest.mark.parametrize("bad_row", ["1,om,5", "3,   ,1", "3,,4"])
def test_invalid_identity_blocks_even_perfect_metrics(upload_case, source, bad_row):
    repo, options, store = upload_case
    with getattr(options, source).open("a") as stream:
        stream.write(bad_row + "\n")
    with pytest.raises(ValueError, match="Duplicate|Blank"):
        run_step4(options, repo=repo, word_store=store, marker_writer=UploadMarkerWriter(repo))
    assert not store.mock_calls


@pytest.mark.parametrize("source", ["reference", "database"])
def test_upload_blocks_reassigned_word_before_writing(upload_case, source):
    repo, options, store = upload_case
    if source == "reference":
        options.reference_csv.write_text("word_id,word,final_level\n1,om,1\n2,casa,2\n")
    else:
        store.fetch_all_word_levels.return_value[1] = MagicMock(
            word_id=2, word="casa", type="N", rarity_level=2
        )
    error = RuntimeError if source == "reference" else ValueError
    with pytest.raises(error, match="identity.*word_id=2"):
        run_step4(options, repo=repo, word_store=store, marker_writer=UploadMarkerWriter(repo))
    store.update_rarity_levels_chunked.assert_not_called()
    assert not options.report_path.exists()


@pytest.mark.parametrize("mode", list(UploadMode))
def test_conflict_prevents_report_and_markers(upload_case, mode):
    repo, options, store = upload_case
    original = options.final_csv_path.read_bytes()
    store.update_rarity_levels_chunked.side_effect = RuntimeError("changed")
    with pytest.raises(RuntimeError, match="changed"):
        run_step4(replace(options, mode=mode), repo=repo, word_store=store,
                  marker_writer=UploadMarkerWriter(repo))
    call = store.update_rarity_levels_chunked.call_args
    assert call.kwargs["expected"][1] == WordLevel(1, 2, "om", "N")
    assert options.final_csv_path.read_bytes() == original
    assert not options.report_path.exists()


def test_empty_candidate_cannot_reset_inventory_with_zero_thresholds(upload_case):
    repo, options, store = upload_case
    options.final_csv_path.write_text("word_id,word,final_level\n")
    options = replace(options, mode=UploadMode.FULL_FALLBACK, min_l1_jaccard=0,
                      min_anchor_l1_precision=0, min_anchor_l1_recall=0)
    with pytest.raises(ValueError, match="Empty"):
        run_step4(options, repo=repo, word_store=store, marker_writer=UploadMarkerWriter(repo))
    assert not store.mock_calls
