"""Offline replay and comparison for a frozen Luna sense-pair campaign."""

import argparse
import json
import math
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from classificator.evaluation.codex_sense_comparison import compare_pairs_csv
from classificator.evaluation.dataset import _sha256
from classificator.evaluation.d1_compatibility import _save, _check_hashes
from compare_d1_sense import compare as verify_d1
from run_codex_sense_pairs import run


def compare(directory, output):
    directory, output = directory.resolve(), output.resolve()
    if output.exists():
        raise FileExistsError(output)
    protocol = json.loads((directory / "protocol.json").read_text())
    source = Path(protocol["source"])
    original = json.loads((source / "protocol.json").read_text())
    _check_hashes(protocol["inputs"] | protocol["implementation"])
    preflight = json.loads((directory / "preflight-verification.json").read_text())
    _check_hashes(preflight["files"])
    _check_hashes(json.loads((directory / "protected-inputs.json").read_text()))
    with TemporaryDirectory() as replay_temp:
        copied = Path(replay_temp) / "run"
        copied.mkdir()
        for name in ["protocol.json", "config.json", "protected-inputs.json"]:
            shutil.copyfile(directory / name, copied / name)
        shutil.copytree(directory / "campaign", copied / "campaign")
        predictions = run(copied, offline=True)
        if (copied / "campaign/predictions.csv").read_bytes() != (
            directory / "campaign/predictions.csv"
        ).read_bytes():
            raise ValueError("Prediction CSV differs from native receipts")
    if len(predictions) != protocol["max_requests"]:
        raise ValueError("Frozen request count differs")
    processes = [json.loads(p.read_text()) for p in (directory / "processes").glob("*.json")]
    processes.sort(key=lambda r: r["started"])
    records = [json.loads(p.read_text()) for p in (directory / "campaign/records").glob("*.json")]
    if len(processes) != len(records) or len(records) != len(predictions):
        raise ValueError("Unexpected process/record count")
    recovery_hashes = {}
    archived_records = []
    archived_processes = []
    for recovery in sorted(directory.glob("recovery-*.json")):
        recovery_hashes[str(recovery)] = _sha256(recovery)
        value = json.loads(recovery.read_text())
        paths = {}
        for item in value["files"]:
            path = Path(item["archived"])
            if (
                not path.is_relative_to(directory / "failed-attempts")
                or _sha256(path) != item["sha256"]
            ):
                raise ValueError("Invalid recovery archive")
            recovery_hashes[str(path)] = item["sha256"]
            paths[path.name] = json.loads(path.read_text())
        if set(paths) != {"record.json", "process.json"}:
            raise ValueError("Incomplete recovery receipt")
        record, process = paths["record.json"], paths["process.json"]
        result = record["result"]
        if (
            result != process["result"]
            or result["returncode"] != 124
            or result["stderr"].strip()
            or [json.loads(line)["type"] for line in result["stdout"].splitlines()]
            != ["thread.started", "turn.started"]
        ):
            raise ValueError("Recovery was not an empty transport timeout")
        successful = [
            r for r in records if r["row"] == record["row"] and r["request"] == record["request"]
        ]
        if (
            len(successful) != 1
            or not process["finished"] <= value["at"] <= successful[0]["started"]
        ):
            raise ValueError("Recovery changed the request or ordering")
        archived_records.append(record)
        archived_processes.append(process)
    archive_files = {str(p) for p in (directory / "failed-attempts").rglob("*.json")}
    if archive_files != {p for p in recovery_hashes if "/failed-attempts/" in p}:
        raise ValueError("Unaccounted failed attempts")
    records += archived_records
    processes += archived_processes
    processes.sort(key=lambda r: r["started"])
    if any(a["finished"] > b["started"] for a, b in zip(processes, processes[1:])):
        raise ValueError("Overlapping process calls")
    from run_codex_sense_pairs import options

    config = json.loads((directory / "config.json").read_text())
    for receipt in [*processes, *records]:
        if (
            any(
                type(receipt[k]) not in [int, float] or not math.isfinite(receipt[k])
                for k in ["started", "finished"]
            )
            or receipt["finished"] < receipt["started"]
        ):
            raise ValueError("Invalid process timestamps")
    for receipt in processes:
        cwd = Path(receipt["cwd"])
        if cwd.parent != Path(protocol["blind_cwd"]) or not cwd.is_dir() or list(cwd.iterdir()):
            raise ValueError("Unexpected working directory")
        expected = [
            protocol["cli"],
            "exec",
            "--ignore-user-config",
            "--skip-git-repo-check",
            "--ephemeral",
            "--json",
            "--sandbox",
            "read-only",
            "--model",
            protocol["model"],
            "--cd",
            str(cwd),
            "--output-schema",
            str(directory / "schema.json"),
            *options(config),
            "-",
        ]
        if receipt["command"] != expected or set(receipt["environment_keys"]) - set(
            protocol["environment_allowlist"]
        ):
            raise ValueError("Unexpected execution configuration")
        matching = [r for r in records if r["result"] == receipt["result"]]
        if (
            len(matching) != 1
            or not matching[0]["started"]
            <= receipt["started"]
            <= receipt["finished"]
            <= matching[0]["finished"]
        ):
            raise ValueError("Process not nested in unique pair receipt")
    native = sorted(json.dumps(r["result"], sort_keys=True) for r in records)
    if native != sorted(json.dumps(r["result"], sort_keys=True) for r in processes):
        raise ValueError("Native process receipts differ")
    with TemporaryDirectory(dir=output.parent) as temp:
        proof = Path(temp) / "d1-proof"
        verify_d1(source, proof, implementation_revision=protocol["d1_revision"])
        bound = json.loads((proof / "report.json").read_text())
        baseline = [
            Path(p)
            for p in bound["inputs"]
            if Path(p).name == "comparison.csv" and "spacy-pos" in p
        ]
        if len(baseline) != 1:
            raise ValueError("Require one bound POS control")
        report = compare_pairs_csv(
            Path(protocol["package"]),
            Path(protocol["frozen"]),
            directory / "campaign",
            Path(original["baseline_run"]) / "campaigns/all/sense",
            source / "campaigns/all/pairs",
            baseline[0],
            output,
        )
        verification = dict(
            pairs=len(predictions),
            processes=len(processes),
            timeouts_without_final_answer=len(archived_processes),
            recovery_hashes=recovery_hashes,
            sequential_nonoverlap=True,
            native_receipts_match=True,
            configured_model=protocol["model"],
            effort=protocol["effort"],
            provider_identity_attested=False,
            observed_tool_calls=0,
            protected_inputs_unchanged=True,
            d1_verification=json.loads((proof / "verification.json").read_text()),
            protocol_sha256=_sha256(directory / "protocol.json"),
            process_hashes={
                str(p): _sha256(p) for p in sorted((directory / "processes").glob("*.json"))
            },
            preflight_sha256=_sha256(directory / "preflight-verification.json"),
            analysis_implementation={
                str(p): _sha256(p)
                for p in [
                    Path(__file__).resolve(),
                    Path(__file__).resolve().parents[1]
                    / "src/classificator/evaluation/codex_sense_comparison.py",
                ]
            },
        )
        _check_hashes(protocol["inputs"] | protocol["implementation"] | recovery_hashes)
        _check_hashes(json.loads((directory / "protected-inputs.json").read_text()))
        _save(output / "verification.json", verification)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.directory, args.output)["with_inference"], indent=2))
