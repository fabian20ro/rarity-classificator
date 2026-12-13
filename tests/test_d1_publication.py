"""Offline CSV evaluations publish only complete runs with stable inputs."""

from pathlib import Path

import pytest

from classificator.evaluation.d1_calibration import evaluate_d1_calibration
from classificator.evaluation.d1_class_bias import evaluate_d1_class_bias
from classificator.evaluation.d1_ordinal import evaluate_d1_ordinal
from classificator.evaluation.d1_temperature import evaluate_d1_temperature
from tests.test_d1_temperature import fixture


@pytest.fixture(
    params=[
        evaluate_d1_calibration,
        evaluate_d1_temperature,
        evaluate_d1_class_bias,
        evaluate_d1_ordinal,
    ]
)
def evaluation(request, tmp_path):
    source = fixture(tmp_path / "in")
    refs = source / "references.csv"
    args = [source, refs]
    if request.param is evaluate_d1_ordinal:
        saved = tmp_path / "saved"
        evaluate_d1_class_bias(source, refs, saved)
        args.append(saved)
    output = tmp_path / "out"
    return lambda: request.param(*args, output), refs, output


def on_manifest(monkeypatch, root, action):
    """Inject a filesystem event after the outer manifest reaches disk."""
    write = Path.write_text

    def intercepted(path, *args, **kwargs):
        result = write(path, *args, **kwargs)
        if path.name == "manifest.json" and path.parent.parent.parent == root:
            action(path.parent)
        return result

    monkeypatch.setattr(Path, "write_text", intercepted)


def test_late_reference_change_prevents_publication(evaluation, monkeypatch):
    run, refs, output = evaluation
    before = set(output.parent.iterdir())
    on_manifest(monkeypatch, output.parent, lambda _: refs.write_bytes(refs.read_bytes() + b"\n"))
    with pytest.raises(ValueError, match="Inputs changed"):
        run()
    assert set(output.parent.iterdir()) == before


def test_concurrent_empty_destination_is_never_replaced(evaluation, monkeypatch):
    run, _, output = evaluation
    on_manifest(monkeypatch, output.parent, lambda _: output.mkdir())
    with pytest.raises(FileExistsError):
        run()
    assert list(output.iterdir()) == []


def test_rejects_modified_nested_predictions_before_publishing(tmp_path, monkeypatch):
    source = fixture(tmp_path / "in")
    output = tmp_path / "out"
    on_manifest(
        monkeypatch,
        tmp_path,
        lambda staged: (staged / "comparators/predictions.csv").write_bytes(b"partial"),
    )
    with pytest.raises(ValueError, match="Artifacts changed"):
        evaluate_d1_temperature(source, source / "references.csv", output)
    assert list(tmp_path.iterdir()) == [source]


def test_rejects_changed_comparator_even_before_outer_manifest(tmp_path, monkeypatch):
    source = fixture(tmp_path / "in")
    output = tmp_path / "out"
    write = Path.write_text

    def corrupt_comparator(path, *args, **kwargs):
        result = write(path, *args, **kwargs)
        if path.name == "fits.json" and (path.parent / "comparators").exists():
            (path.parent / "comparators/predictions.csv").write_bytes(b"partial")
        return result

    monkeypatch.setattr(Path, "write_text", corrupt_comparator)
    with pytest.raises(ValueError, match="Artifacts changed"):
        evaluate_d1_temperature(source, source / "references.csv", output)
    assert list(tmp_path.iterdir()) == [source]


def test_missing_severe_export_cannot_be_sealed_as_complete(evaluation, monkeypatch):
    run, _, output = evaluation
    original = Path.open

    def incomplete(path, mode="r", *args, **kwargs):
        if path.name == "severe-cases.csv" and "w" in mode:
            from io import StringIO

            return StringIO()
        return original(path, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", incomplete)
    with pytest.raises(ValueError, match="Incomplete"):
        run()
    assert not output.exists()
