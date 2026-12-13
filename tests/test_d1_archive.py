"""Read-only checks on the frozen CSV comparison boundary."""

import hashlib
import json

import pytest

from classificator.evaluation.d1_archive import verify_archive
from classificator.evaluation.d1_ordinal import evaluate_d1_ordinal
from tests.test_d1_ordinal import source_pack


@pytest.fixture
def pack(tmp_path):
    source, saved = source_pack(tmp_path, [0.6, 0, 0, 0, 0.4])
    return source, saved


def test_ordinal_rejects_damaged_nested_report_before_reuse(pack, tmp_path):
    source, saved = pack
    (saved / "comparators/report.json").write_text("{}")
    with pytest.raises(ValueError, match="report.json"):
        evaluate_d1_ordinal(source, source / "references.csv", saved, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_moved_ordinal_archive_verifies_without_touching_original_paths(pack, tmp_path):

    source, saved = pack
    out = tmp_path / "out"
    evaluate_d1_ordinal(source, source / "references.csv", saved, out)
    moved = tmp_path / "moved"
    moved.mkdir()
    for path in (source, saved, out):
        path.rename(moved / path.name)

    def snapshot():
        return {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in moved.rglob("*") if p.is_file()}

    before = snapshot()
    result = verify_archive(
        moved / "out", moved / "in", moved / "in/references.csv", moved / "saved"
    )
    assert result["policy"] == "d1-fixed-ordinal-excess-v1"
    assert snapshot() == before


def test_resealed_parent_does_not_hide_broken_child(pack):
    source, saved = pack
    name = "comparators/fits.json"
    (saved / name).write_text("{}")
    manifest = json.loads((saved / "manifest.json").read_text())
    manifest["artifacts"][name] = hashlib.sha256(b"{}").hexdigest()
    (saved / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="fits.json"):
        verify_archive(saved, source, source / "references.csv")


@pytest.mark.parametrize(
    "defect", ["omitted", "unknown", "symlink", "duplicate", "swapped", "untracked"]
)
def test_invalid_archive_cannot_pass_by_editing_the_inventory(pack, defect):
    source, saved = pack
    path = saved / "manifest.json"
    manifest = json.loads(path.read_text())
    if defect == "omitted":
        del manifest["artifacts"]["fits.json"]
    if defect == "unknown":
        manifest["policy"] = "unknown"
    if defect == "symlink":
        (saved / "fits.json").rename(saved / "copy")
        (saved / "fits.json").symlink_to("copy")
    if defect == "swapped":
        a, b, _ = manifest["inputs"]
        hashes = manifest["inputs"]
        hashes[a], hashes[b] = hashes[b], hashes[a]
    if defect == "untracked":
        (saved / "unexpected.csv").write_text("extra")
    text = json.dumps(manifest)
    if defect == "duplicate":
        text = '{"policy":"other",' + text[1:]
    path.write_text(text)
    with pytest.raises(ValueError):
        verify_archive(saved, source, source / "references.csv")


@pytest.mark.parametrize(
    "name,count", [("score-v3", 3), ("temperature", 9), ("class-bias", 15), ("ordinal", 4)]
)
def test_verify_historical_archive_with_unsealed_audits(name, count):
    from pathlib import Path

    base = Path(__file__).resolve().parents[1] / "docs/research"
    source = base / "2026-11-08-d1-score-v3/inputs"
    result = verify_archive(
        base / f"2026-11-08-d1-{name}",
        source,
        source / "references.csv",
        base / "2026-11-08-d1-class-bias" if name == "ordinal" else None,
    )
    assert "audit.json" in result["unverified"]
    assert len(result["artifacts"]) == count


def test_changed_protocol_cannot_claim_different_inputs(pack):
    source, saved = pack
    protocol = saved / "protocol.json"
    values = json.loads(protocol.read_text())
    values["inputs"] = {}
    protocol.write_text(json.dumps(values))
    manifest = json.loads((saved / "manifest.json").read_text())
    manifest["artifacts"]["protocol.json"] = hashlib.sha256(protocol.read_bytes()).hexdigest()
    (saved / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="protocol"):
        verify_archive(saved, source, source / "references.csv")


def test_cli_lists_unsealed_files_and_fails_on_corruption(pack, capsys):
    from scripts.verify_d1_archive import main

    source, saved = pack
    args = list(map(str, (saved, source, source / "references.csv")))
    (saved / "audit.json").write_text("{}")
    assert main(args) == 0
    assert json.loads(capsys.readouterr().out)["unverified"] == ["audit.json"]
    (saved / "report.json").write_text("{}")
    assert main(args) == 1
    assert "report.json" in capsys.readouterr().err


def test_never_silently_ignores_explicit_comparison(pack):
    source, saved = pack
    with pytest.raises(ValueError, match="ordinal"):
        verify_archive(saved, source, source / "references.csv", saved)
