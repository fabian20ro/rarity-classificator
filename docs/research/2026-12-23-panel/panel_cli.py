"""Read-only preflight by default. Collection needs an explicit command."""

import argparse
import json
import os
import subprocess
from pathlib import Path

import requests
from panel_adapters import catalog, gpt_vote, loaded_instance, local_vote
from panel_runner import ROOT, execute

config = json.loads((ROOT / "config.json").read_text())


def check_local(models, require=False):
    status = {}
    for role in ("nemotron", "muse"):
        spec = config[role]
        matches = [m for m in models if m["key"] == spec["key"]]
        status[role] = "missing"
        if len(matches) == 1:
            m = matches[0]
            ok = m["type"] == spec["type"] and (
                all(m[k] == spec[k] for k in ("architecture", "format", "size_bytes"))
                and m["quantization"]["name"] == spec["quantization"]
            )
            status[role] = "installed" if ok else "mismatch"
    if require and set(status.values()) != {"installed"}:
        raise RuntimeError(str(status))
    return status


def check_gpt():
    home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    models = json.loads((home / "models_cache.json").read_text())["models"]
    spec = config["gpt"]
    cli = subprocess.check_output(["codex", "--version"], text=True).strip()
    if cli != "codex-cli " + spec["cli"]:
        raise RuntimeError("Codex version changed")
    if not any(
        m["slug"] == spec["key"]
        and any(e["effort"] == spec["effort"] for e in m["supported_reasoning_levels"])
        for m in models
    ):
        raise RuntimeError("Configured GPT absent from local catalog")
    subprocess.run(["codex", "login", "status"], check=True, capture_output=True)
    return "catalog and login checked"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "mode", choices=("check", "collect"), nargs="?", default="check"
    )
    parser.add_argument("--pack", type=Path)
    args = parser.parse_args()
    with requests.Session() as session:
        session.trust_env = False
        if key := os.getenv("LMSTUDIO_API_KEY"):
            session.headers["Authorization"] = "Bearer " + key
        status = check_local(catalog(session), require=args.mode == "collect")
        print(dict(gpt=check_gpt(), **status))
        if args.mode == "check":
            return
        if not args.pack:
            parser.error("Specify --pack")

        def vote(role, text):
            if role == "gpt":
                return gpt_vote(config[role], text)
            return local_vote(session, config[role], text)

        def guard(role):
            if role != "gpt":
                loaded_instance(session, config[role])

        print(
            execute(args.pack, args.pack.parent / "panel-dev", config, vote, guard),
            "review cards",
        )


if __name__ == "__main__":
    main()
