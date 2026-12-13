"""Manifest and sequential checkpoint rules shared by D1 and Luna."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .dataset import _sha256, _write_csv, read_bound_manifest, relative_inputs


def _save(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    temp.replace(path)


def _check_hashes(hashes):
    if any(_sha256(Path(p)) != digest for p, digest in hashes.items()):
        raise ValueError("Source changed")


def validate_receipt_prefix(out, names):
    """Only an unfinished suffix can safely be submitted in a sequential campaign."""
    records = out / "records"
    present = {p.name for p in records.iterdir()} if records.exists() else set()
    if len(set(names)) != len(names) or present != set(names[: len(present)]):
        raise ValueError("Unexpected checkpoint or gap in campaign history")
    if len(present) < len(names) and (out / "predictions.csv").exists():
        raise ValueError("Missing checkpoint from published campaign")


def campaign_history(out, rows, key):
    """Check the on-disk prefix without creating files, including before model load."""
    records = out / "records"
    manifest = out / "manifest.json"
    names = [row[key] + ".json" for row in rows]
    validate_receipt_prefix(out, names)
    if manifest.exists():
        return read_bound_manifest(manifest)
    if (records.exists() and any(records.iterdir())) or (out / "predictions.csv").exists():
        raise ValueError("Missing campaign manifest for existing checkpoints")
    return None


def prepare_records(out, config, rows, key, *, offline=False):
    """Caller holds the writer lock except during read-only replay."""
    records = out / "records"
    manifest = out / "manifest.json"
    saved = campaign_history(out, rows, key)
    if saved is not None and saved != config:
        raise ValueError("Campaign configuration changed")
    if offline and saved is None:
        raise ValueError("Missing campaign manifest")
    if not offline:
        records.mkdir(parents=True, exist_ok=True)
        if not manifest.exists():
            _save(manifest, dict(config, inputs=relative_inputs(out, config["inputs"])))
    return records


def publish_predictions(out, hashes, predictions, *, fields=None, offline=False):
    _check_hashes(hashes)
    with TemporaryDirectory(dir=None if offline else out) as temp:
        rebuilt = Path(temp) / "predictions.csv"
        _write_csv(rebuilt, fields if fields is not None else list(predictions[0]), predictions)
        saved = out / "predictions.csv"
        if offline:
            if not saved.is_file() or rebuilt.read_bytes() != saved.read_bytes():
                raise ValueError("Prediction CSV differs from native receipts")
        else:
            rebuilt.replace(saved)
    return predictions
