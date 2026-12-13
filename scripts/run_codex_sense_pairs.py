"""Run/replay a frozen, sequential GPT Luna sense-pair campaign (no database)."""

import argparse
import json
import os
import subprocess
import time
from pathlib import Path
from classificator.evaluation.codex_sense_pairs import collect_pairs_csv
from classificator.evaluation.dataset import _sha256
from classificator.evaluation.semantic_campaign import _check_hashes


def options(config):
    args = []
    for key, value in config.items():
        encoded = (
            (
                "["
                + ",".join("{path=" + json.dumps(x["path"]) + ",enabled=false}" for x in value)
                + "]"
            )
            if isinstance(value, list)
            else json.dumps(value, ensure_ascii=False)
        )
        args += ["-c", key + "=" + encoded]
    return args


def replay_receipts(directory, *, package=None, frozen=None):
    """Check only the frozen data, protocol digest, native receipts and CSV."""
    directory = directory.resolve()
    path = directory / "protocol.json"
    protocol = json.loads(path.read_text())
    return collect_pairs_csv(
        (package or directory / protocol["package"]).resolve(),
        (frozen or directory / protocol["frozen"]).resolve(),
        directory / "campaign",
        executor=None,
        runtime={"protocol_sha256": _sha256(path)},
        offline=True,
    )


def run(directory, *, offline=False):
    directory = directory.resolve()
    protocol = json.loads((directory / "protocol.json").read_text())
    _check_hashes(protocol["inputs"] | protocol["implementation"])
    protected = json.loads((directory / "protected-inputs.json").read_text())
    _check_hashes(protected)
    config = json.loads((directory / "config.json").read_text())
    env = {k: os.environ[k] for k in protocol["environment_allowlist"] if k in os.environ}
    blind = Path(protocol["blind_cwd"])
    count = 0

    def execute(request):
        nonlocal count
        if offline:
            raise RuntimeError("Missing receipt; offline replay cannot invoke model")
        count += 1
        cwd = blind / str(time.time_ns())
        cwd.mkdir(parents=True)
        args = [
            protocol["cli"],
            "exec",
            "--ignore-user-config",
            "--skip-git-repo-check",
            "--ephemeral",
            "--json",
            "--sandbox",
            "read-only",
            "--model",
            request["model"],
            "--cd",
            str(cwd),
            "--output-schema",
            str(directory / "schema.json"),
            *options(config),
            "-",
        ]
        started = time.time()
        try:
            result = subprocess.run(
                args,
                input=json.dumps(request["input"], ensure_ascii=False),
                capture_output=True,
                text=True,
                cwd=cwd,
                env=env,
                timeout=180,
            )
            native = dict(returncode=result.returncode, stdout=result.stdout, stderr=result.stderr)
        except subprocess.TimeoutExpired as exc:
            text = lambda v: v.decode() if isinstance(v, bytes) else v or ""
            native = dict(returncode=124, stdout=text(exc.stdout), stderr=text(exc.stderr))
        receipt = dict(
            result=native,
            started=started,
            finished=time.time(),
            command=args,
            cwd=str(cwd),
            environment_keys=sorted(env),
        )
        p = directory / "processes"
        p.mkdir(exist_ok=True)
        (p / (cwd.name + ".json")).write_text(json.dumps(receipt, ensure_ascii=False, indent=2))
        if list(cwd.iterdir()):
            raise RuntimeError("Unexpected model filesystem side effect")
        print(f"Completed sequential session {count}", flush=True)
        return native

    try:
        return collect_pairs_csv(
            Path(protocol["package"]),
            Path(protocol["frozen"]),
            directory / "campaign",
            executor=execute,
            offline=offline,
            runtime={"protocol_sha256": _sha256(directory / "protocol.json")},
        )
    finally:
        _check_hashes(protected)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--offline", action="store_true")
    mode.add_argument(
        "--receipts-only",
        action="store_true",
        help="Offline CSV replay without attesting the historical runtime or unrelated files",
    )
    parser.add_argument("--package", type=Path)
    parser.add_argument("--frozen", type=Path)
    args = parser.parse_args()
    if args.receipts_only:
        rows = replay_receipts(args.directory, package=args.package, frozen=args.frozen)
        print("Receipt-only replay (runtime not verified), pairs:", len(rows))
    elif args.package or args.frozen:
        parser.error("--package and --frozen require --receipts-only")
    else:
        print("Verified pairs:", len(run(args.directory, offline=args.offline)))
