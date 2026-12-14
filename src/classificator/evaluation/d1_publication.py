"""Publish an offline D1 experiment and its nested comparisons as one directory."""

from contextlib import contextmanager
import ctypes
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from .dataset import _sha256
from .d1_archive import CHILD, required_files, validate_results


def _fingerprints(paths):
    return {str(path.resolve()): _sha256(path) for path in paths}


def _artifacts(staged):
    return {
        str(path.relative_to(staged)): _sha256(path)
        for path in sorted(staged.rglob("*"))
        if path.is_file() and path != staged / "manifest.json"
    }


@contextmanager
def publication(
    output_dir,
    policy,
    input_dir,
    references_csv,
    *,
    comparison_dir=None,
    metadata=None,
):
    """Capture provenance before evaluation and validate again before publishing."""
    output = Path(output_dir)
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    sources = [
        Path(input_dir) / "features.csv",
        Path(input_dir) / "inputs.json",
        Path(references_csv),
    ]
    if comparison_dir is not None:
        sources.extend(Path(comparison_dir) / name for name in ("predictions.csv", "manifest.json"))
    inputs = _fingerprints(sources)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent, prefix=".d1-") as temporary:
        staged = Path(temporary) / "output"
        staged.mkdir()
        yield staged, inputs
        artifacts = _artifacts(staged)
        expected = required_files(policy)
        if policy in CHILD:
            expected.add("comparators/manifest.json")
        if missing := expected.difference(artifacts):
            raise ValueError(f"Incomplete D1 output: {sorted(missing)}")
        if "comparators/manifest.json" in expected:
            nested = json.loads((staged / "comparators/manifest.json").read_text())
            actual = {
                name.removeprefix("comparators/"): digest
                for name, digest in artifacts.items()
                if name.startswith("comparators/") and name != "comparators/manifest.json"
            }
            if nested["artifacts"] != actual or nested["inputs"] != inputs:
                raise ValueError("Artifacts changed in nested comparison")
        validate_results(staged, policy, input_dir, references_csv, comparison_dir)
        manifest = dict(policy=policy, inputs=inputs, **(metadata or {}), artifacts=artifacts)
        encoded = json.dumps(manifest, indent=2) + "\n"
        receipt = staged / "manifest.json"
        receipt.write_text(encoded)
        if receipt.read_text() != encoded or _artifacts(staged) != artifacts:
            raise ValueError("Artifacts changed during publication")
        if _fingerprints(sources) != inputs:
            raise ValueError("Inputs changed during evaluation")
        _rename_exclusive(staged, output)


def _rename_exclusive(staged, output):
    """POSIX rename alone can silently replace a concurrent empty directory."""
    if os.name == "nt":
        staged.rename(output)  # Windows already refuses existing destinations.
        return
    libc = ctypes.CDLL(None, use_errno=True)
    src, dst = os.fsencode(staged), os.fsencode(output)
    if sys.platform == "darwin":
        result = libc.renamex_np(src, dst, 0x4)  # RENAME_EXCL
    elif sys.platform == "linux" and hasattr(libc, "renameat2"):
        result = libc.renameat2(-100, src, -100, dst, 1)  # AT_FDCWD, RENAME_NOREPLACE
    else:
        raise NotImplementedError("Atomic no-replace directory rename unavailable")
    if result:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), str(output))
