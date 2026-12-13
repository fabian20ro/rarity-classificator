"""Run a frozen local Score protocol, sequentially, with RAM gates and checkpoints.

Usage: PYTHONPATH=src python scripts/run_d1_score_experiment.py RUN_DIRECTORY
The directory supplies protocol.json, input CSVs and native question JSONs.
No human references enter this runner. Model management is explicit and local.
"""

import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from unittest.mock import patch

import requests

from classificator.evaluation.d1_score import collect_d1_score_csv

LMS = "/Users/fabian/.lmstudio/bin/lms"
URL = "http://127.0.0.1:1234"


def main(out):
    out = Path(out).resolve()
    protocol = json.loads((out / "protocol.json").read_text())
    model = protocol["model"]
    usage = protocol.get("kind") == "usage-v1"
    numeric = protocol.get("kind") == "numeric-v1"
    axes = protocol.get("kind") == "context-axes-v1"
    observed = protocol.get("kind") == "observed-pos-v1"
    pairs = protocol.get("kind") == "sense-pairs-v1"
    sense = protocol.get("kind") == "occurrence-sense-v1"
    semantic = protocol.get("kind") == "compatibility-v1" or axes or observed

    def sha(path):
        with Path(path).open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()

    def append(name, value):
        with (out / name).open("a") as stream:
            stream.write(json.dumps(value, ensure_ascii=False) + "\n")

    def save(name, value):
        (out / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")

    for name, digest in protocol["inputs"].items():
        assert sha(out / name) == digest, name
    for name, digest in protocol["implementation"].items():
        assert sha(name) == digest, name
    assert sha(protocol["model_file"]) == protocol["model_file_sha256"]
    protected = json.loads((out / "protected-inputs.json").read_text())

    def check_protected():
        for name, digest in protected.items():
            assert sha(name) == digest, name

    plain = requests.Session()
    plain.trust_env = False

    def models():
        result = plain.get(URL + "/api/v1/models", timeout=30)
        result.raise_for_status()
        return result.json()

    def generator_idle():
        try:
            result = plain.get("http://127.0.0.1:8000/api/status", timeout=5)
        except requests.ConnectionError as exc:
            chain = exc
            seen = set()
            refused = False
            while chain is not None and id(chain) not in seen:
                seen.add(id(chain))
                refused |= isinstance(chain, ConnectionRefusedError)
                chain = chain.__cause__ or chain.__context__
            if not protocol.get("generator_allow_connection_refused", False) or not refused:
                raise
            append("generator-checks.jsonl", dict(at=time.time(), status="connection_refused"))
            return
        result.raise_for_status()
        state = result.json()
        if state.get("current_task") or state.get("queue_length") or state.get("pending_count"):
            raise RuntimeError("Competing generator active; wait, do not interrupt")

    def remove_qwen():
        inventory = models()
        for entry in inventory["models"]:
            if entry["key"] == "qwen3.8-27b-splash":
                for instance in entry.get("loaded_instances", []):
                    subprocess.run([LMS, "unload", instance["id"]], check=True, capture_output=True)
                    append("qwen-unloads.jsonl", dict(at=time.time(), instance=instance["id"]))
                    time.sleep(3)  # unload acknowledgement precedes memory release
        return models()

    def memory(stage):
        raw = subprocess.check_output(["/usr/bin/vm_stat"], text=True)
        size = int(re.search(r"page size of (\d+)", raw)[1])
        pages = {k: int(v) for k, v in re.findall(r"^(Pages [^:]+):\s+(\d+)\.", raw, re.M)}
        pressure = subprocess.check_output(["/usr/bin/memory_pressure", "-Q"], text=True)
        total = int(re.search(r"system has (\d+)", pressure)[1])
        pct = int(re.search(r"free percentage: (\d+)%", pressure)[1])
        value = dict(
            at=time.time(),
            stage=stage,
            available_proxy_bytes=sum(
                pages[k] for k in ["Pages free", "Pages inactive", "Pages speculative"]
            )
            * size,
            os_free_percentage=pct,
            os_free_proxy_bytes=total * pct / 100,
        )
        append("memory.jsonl", value)
        return value

    count = 0
    owned = None
    pinned = None

    class GuardedSession(requests.Session):
        def request(self, method, url, **kwargs):
            nonlocal count, pinned
            if not url.startswith(URL + "/"):
                raise RuntimeError("Only local LM Studio permitted")
            if method.upper() == "POST":
                assert url == URL + "/v1/systemone"
                generator_idle()
                inventory = remove_qwen()
                active = [
                    (m, i) for m in inventory["models"] for i in m.get("loaded_instances", [])
                ]
                if len(active) != 1 or active[0][0]["key"] != model or active[0][1]["id"] != owned:
                    raise RuntimeError("Model evicted or another model loaded; checkpoint retained")
                identity = json.dumps(active[0][0], sort_keys=True)
                if pinned is not None and identity != pinned:
                    raise RuntimeError("Model identity/config changed during experiment")
                pinned = identity
                mem = memory("before-request")
                if mem["available_proxy_bytes"] < 2 * 2**30 or mem["os_free_percentage"] < 10:
                    raise RuntimeError("RAM reserve below gate; no inference")
                existing = out / "transfers.jsonl"
                sent = sum(1 for _ in existing.open()) if existing.exists() else 0
                if sent >= protocol["max_requests"]:
                    raise RuntimeError("Frozen request budget exhausted")
                count += 1
                start = time.time()
                # Intent journal counts failed transports too; never exceeds frozen budget.
                append("transfers.jsonl", dict(at=start, word=kwargs["json"]["state"]["word"]))
                result = super().request(method, url, **kwargs)
                append(
                    "completed-transfers.jsonl",
                    dict(start=start, finish=time.time(), status=result.status_code),
                )
                if count == 1 or count % 25 == 0:
                    print(
                        f"Sequential requests this run: {count}; RAM {mem['available_proxy_bytes'] / 2**30:.2f} GiB",
                        flush=True,
                    )
                return result
            return super().request(method, url, **kwargs)

    from classificator.evaluation.lexical_evidence import read_lexical_evidence
    from classificator.evaluation.dataset import _vocabulary
    from classificator.models import BaseWordRow

    for cohort, arm in protocol["schedule"]:
        inputs = out / "inputs" / cohort
        items = [
            BaseWordRow(int(r["word_id"]), r["word"], r["type"])
            for r in _vocabulary(inputs / "vocabulary.csv")
        ]
        if pairs:
            from classificator.evaluation.d1_sense_pairs import pair_inputs, QUESTION

            rows, selected, _ = pair_inputs(protocol["package_dir"], policy=protocol["policy"])
            frozen = json.loads((out / "frozen-requests.json").read_text())
            if (
                frozen != rows
                or any(
                    list(a["question"]["criteria"]) != list(b["question"]["criteria"])
                    for a, b in zip(frozen, rows)
                )
                or protocol["schedule"] != [["all", "pairs"]]
                or len(rows) != protocol["max_requests"]
                or sum(r["occurrences"] for r in selected) != protocol["occurrences"]
                or json.loads((out / "questions/pairs.json").read_text()) != QUESTION
            ):
                raise ValueError("Frozen pair requests/order differ")
        elif sense:
            from classificator.evaluation.d1_sense import sense_inputs, QUESTION

            rows, _ = sense_inputs(protocol["package_dir"])
            if (
                json.loads((out / "frozen-requests.json").read_text()) != rows
                or protocol["schedule"] != [["all", "sense"]]
                or len(rows) != protocol["occurrences"]
                or sum(bool(r["sense_map"]) for r in rows) != protocol["max_requests"]
                or json.loads((out / "questions/sense.json").read_text()) != QUESTION
            ):
                raise ValueError("Frozen sense requests differ from source projection")
        elif semantic:
            from classificator.evaluation.d1_compatibility import (
                compatibility_inputs,
                compatibility_question,
            )

            rows = compatibility_inputs(
                inputs / "vocabulary.csv",
                protocol["package_dir"],
                variant=arm if axes or observed else "joint",
            )
            assert len(rows) * len(protocol["schedule"]) == protocol["max_requests"]
            assert json.loads(
                (out / "questions" / f"{arm}.json").read_text()
            ) == compatibility_question(arm if axes or observed else "joint")
        elif numeric:
            from classificator.evaluation.d1_numeric import numeric_inputs

            numeric_inputs(inputs / "vocabulary.csv", protocol["package_dir"], arm)
        elif usage:
            from classificator.evaluation.d1_usage import usage_inputs

            usage_inputs(inputs / "vocabulary.csv", protocol["package_dir"], arm)
        else:
            read_lexical_evidence(
                inputs / ("historical.csv" if arm == "A" else "corrected.csv"),
                items,
                allow_historical_incomplete=(arm == "A"),
            )
        if pairs or sense or semantic:
            campaign = out / "campaigns" / cohort / arm
            from classificator.evaluation.d1_compatibility import validate_receipt_prefix
            from classificator.evaluation.dataset import read_bound_manifest

            key = "request_id" if pairs else "record_id" if sense else "context_id"
            names = [row[key] + ".json" for row in rows]
            validate_receipt_prefix(campaign, names)
            manifest = campaign / "manifest.json"
            if not manifest.exists():
                if (campaign / "records").exists() and any((campaign / "records").iterdir()):
                    raise ValueError("Orphan checkpoint before model load")
                continue
            saved = read_bound_manifest(manifest)
            previous = saved["runtime"]
            if (
                saved["model"] != model
                or previous["protocol_sha256"] != sha(out / "protocol.json")
                or previous["runner_sha256"] != sha(__file__)
                or previous["load_config"] != protocol["runtime"]
                or previous["model_file_sha256"] != protocol["model_file_sha256"]
            ):
                raise ValueError("Campaign checkpoint runtime changed")
            if pairs:
                from classificator.evaluation.d1_sense_pairs import _project
            elif sense:
                from classificator.evaluation.d1_sense import _project
            else:
                from classificator.evaluation.d1_compatibility import validate_compatibility_receipt

            for row, name in zip(rows, names):
                path = campaign / "records" / name
                if not path.exists():
                    break
                receipt = json.loads(path.read_text())
                if semantic:
                    validate_compatibility_receipt(
                        receipt,
                        row,
                        compatibility_question(arm if axes or observed else "joint"),
                        model,
                    )
                else:
                    _project(row, receipt, model)
    check_protected()
    generator_idle()
    try:
        initial = remove_qwen()
        if any(m.get("loaded_instances") for m in initial["models"]):
            raise RuntimeError("Another model already loaded; no ownership assumed")
        pre = memory("before-load")
        save("pre-load.json", dict(models=initial, memory=pre))
        if pre["available_proxy_bytes"] < 12 * 2**30 or pre["os_free_proxy_bytes"] < 13.32 * 2**30:
            raise RuntimeError("Insufficient pre-load RAM reserve")
        response = plain.post(
            URL + "/api/v1/models/load",
            json=dict(model=model, **protocol["runtime"], echo_load_config=True),
            timeout=180,
        )
        (out / "load.json").write_text(response.text)
        response.raise_for_status()
        owned = response.json()["instance_id"]
        assert all(response.json()["load_config"][k] == v for k, v in protocol["runtime"].items())
        runtime = dict(
            protocol_sha256=sha(out / "protocol.json"),
            runner_sha256=sha(__file__),
            runtime_inventory=subprocess.check_output([LMS, "runtime", "ls"], text=True),
            model_file_sha256=protocol["model_file_sha256"],
            load_config=protocol["runtime"],
        )
        session = GuardedSession()
        session.trust_env = False
        with patch("psycopg.connect", side_effect=AssertionError("DB forbidden")):
            for cohort, arm in protocol["schedule"]:
                inputs = out / "inputs" / cohort
                print(f"Start cohort={cohort} arm={arm}", flush=True)
                question = json.loads((out / "questions" / f"{arm}.json").read_text())
                if pairs:
                    from classificator.evaluation.d1_sense_pairs import collect_pairs_csv

                    collect_pairs_csv(
                        protocol["package_dir"],
                        out / "campaigns" / cohort / arm,
                        model=model,
                        http=session,
                        runtime=runtime,
                        policy=protocol["policy"],
                    )
                elif sense:
                    from classificator.evaluation.d1_sense import collect_sense_csv

                    collect_sense_csv(
                        protocol["package_dir"],
                        out / "campaigns" / cohort / arm,
                        model=model,
                        http=session,
                        runtime=runtime,
                    )
                elif semantic:
                    from classificator.evaluation.d1_compatibility import collect_compatibility_csv

                    collect_compatibility_csv(
                        inputs / "vocabulary.csv",
                        protocol["package_dir"],
                        out / "campaigns" / cohort / arm,
                        model=model,
                        http=session,
                        runtime=runtime,
                        variant=arm if axes or observed else "joint",
                    )
                elif numeric:
                    from classificator.evaluation.d1_numeric import collect_d1_numeric_csv

                    collect_d1_numeric_csv(
                        inputs / "vocabulary.csv",
                        protocol["package_dir"],
                        out / "campaigns" / cohort / arm,
                        arm=arm,
                        model=model,
                        question=question,
                        http=session,
                        runtime=runtime,
                    )
                elif usage:
                    from classificator.evaluation.d1_usage import collect_d1_usage_csv

                    collect_d1_usage_csv(
                        inputs / "vocabulary.csv",
                        protocol["package_dir"],
                        out / "campaigns" / cohort / arm,
                        arm=arm,
                        model=model,
                        question=question,
                        http=session,
                        runtime=runtime,
                    )
                else:
                    collect_d1_score_csv(
                        inputs / "vocabulary.csv",
                        inputs / ("historical.csv" if arm == "A" else "corrected.csv"),
                        out / "campaigns" / cohort / arm,
                        model=model,
                        question=question,
                        http=session,
                        runtime=runtime,
                        allow_historical_incomplete=(arm == "A"),
                    )
        print("COMPLETE", flush=True)
    finally:
        if owned and any(
            i["id"] == owned for m in models()["models"] for i in m.get("loaded_instances", [])
        ):
            subprocess.run([LMS, "unload", owned], check=True, capture_output=True)
        check_protected()
        save(
            "post-run.json",
            dict(
                models=models(),
                memory=memory("after-unload"),
                requests_this_invocation=count,
                protected_inputs_unchanged=len(protected),
            ),
        )
        print("Protected inputs verified; owned D1 unloaded.", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
