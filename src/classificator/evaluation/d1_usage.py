"""Audited usage package -> sequential native D1 Score campaigns, without labels."""

import copy
import json
import math
from pathlib import Path

from ..models import BaseWordRow
from ..scoring.d1 import D1Scorer
from .campaign import run_campaign
from .dataset import resolve_inputs, _sha256, _vocabulary, _read_csv
from .lexical_evidence import read_lexical_evidence
from .judge_comparison import _indexed


def usage_inputs(vocabulary_csv, package_dir, arm):
    """Validate/project a frozen evidence pack before model loading or HTTP."""
    if arm not in {"A", "B", "C"}:
        raise ValueError("Unknown usage arm")
    package_dir = Path(package_dir)
    items = [
        BaseWordRow(int(r["word_id"]), r["word"], r["type"])
        for r in _vocabulary(Path(vocabulary_csv))
    ]
    manifest = json.loads((package_dir / "manifest.json").read_text())
    if manifest["policy"] != "local-usage-evidence-v1" or set(manifest["artifacts"]) != {
        "evidence.csv",
        "contexts.csv",
        "prompt-evidence.jsonl",
        "coverage.json",
        "source-provenance.json",
    }:
        raise ValueError("Unsupported usage package")
    for name, digest in manifest["artifacts"].items():
        if _sha256(package_dir / name) != digest:
            raise ValueError("Changed package artifact")
    sources = resolve_inputs(package_dir, manifest["inputs"])
    for name, digest in sources.items():
        if _sha256(Path(name)) != digest:
            raise ValueError("Changed usage source")
    lexical_paths = [Path(name) for name in sources if Path(name).name == "lexical.csv"]
    if len(lexical_paths) != 1:
        raise ValueError("Require bound lexical source")
    table = _indexed(package_dir / "evidence.csv", {"word", "cohort"})
    full_items = [BaseWordRow(int(wid), r["word"], "N") for wid, r in table.items()]
    lexical = read_lexical_evidence(lexical_paths[0], full_items)
    contexts = _read_csv(
        package_dir / "contexts.csv",
        {"word_id", "decision", "context_id", "context", "observed_pos"},
    )
    packets = {}
    for line in (package_dir / "prompt-evidence.jsonl").read_text().splitlines():
        packet = json.loads(line)
        if set(packet) != {
            "word_id",
            "word",
            "valid_pos",
            "lexical",
            "wordfreq",
            "fineweb",
            "corola",
            "contexts",
            "limitations",
        }:
            raise ValueError("Usage schema forbids labels or extra fields")
        wid = int(packet["word_id"])
        key = str(wid)
        if wid in packets or key not in table or packet["word"] != table[key]["word"]:
            raise ValueError("Usage identity/duplicate mismatch")
        if packet["lexical"] != lexical[wid] or packet["valid_pos"] != lexical[wid]["valid_pos"]:
            raise ValueError("Changed lexical data")
        row = table[key]
        expected = {
            "wordfreq": dict(
                frequency=float(row["wordfreq_frequency"]) if row["wordfreq_frequency"] else None,
                status=row["wordfreq_status"],
            ),
            "fineweb": {
                k: (
                    row["fineweb_" + k]
                    if k == "status"
                    else (
                        float(row["fineweb_" + k]) if k == "frequency" else int(row["fineweb_" + k])
                    )
                )
                for k in [
                    "count",
                    "document_count",
                    "host_count",
                    "token_total",
                    "frequency",
                    "status",
                ]
            },
            "corola": dict(
                count=int(row["corola_count"]),
                token_total=int(row["corola_token_total"]),
                frequency=float(row["corola_frequency"]),
                status=row["corola_status"],
                document_count=None,
                context_status="not_available",
            ),
        }
        for source, value in expected.items():
            if packet[source] != value or any(
                type(packet[source][k]) is not type(v) for k, v in value.items()
            ):
                raise ValueError("Usage numbers differ from evidence CSV")
            for number in value.values():
                if isinstance(number, (int, float)) and (not math.isfinite(number) or number < 0):
                    raise ValueError("Invalid usage number")
        eligible = [c for c in contexts if c["word_id"] == key and c["decision"] == "eligible"]
        expected_contexts = [
            dict(
                source="fineweb",
                context_id=c["context_id"],
                text=c["context"],
                url=c["url"],
                crawl_year=int(c["crawl_year"]),
                document_sha256=c["document_sha256"],
                snippet_sha256=c["snippet_sha256"],
                observed_pos=c["observed_pos"],
            )
            for c in eligible
        ]
        if packet["contexts"] != expected_contexts:
            raise ValueError("Context differs from eligible audited witnesses")
        packets[wid] = packet
    if set(packets) != {int(w) for w in table}:
        raise ValueError("Incomplete usage package")
    if any(i.word_id not in packets or packets[i.word_id]["word"] != i.word for i in items):
        raise ValueError("Vocabulary/package mismatch")
    evidence = {}
    for item in items:
        packet = packets[item.word_id]
        value = copy.deepcopy(packet["lexical"])
        if arm in {"B", "C"}:
            value["usage"] = {name: packet[name] for name in ["wordfreq", "fineweb", "corola"]}
        if arm == "C" and packet["contexts"]:
            value["usage"]["contexts"] = [
                dict(text=c["text"], observed_pos=c["observed_pos"], crawl_year=c["crawl_year"])
                for c in packet["contexts"]
            ]
        evidence[item.word_id] = value
    return items, evidence


def collect_d1_usage_csv(
    vocabulary_csv,
    package_dir,
    output_dir,
    *,
    arm,
    model,
    question,
    base_url="http://127.0.0.1:1234",
    http=None,
    runtime=None,
    retry_failed=False,
):
    items, evidence = usage_inputs(vocabulary_csv, package_dir, arm)
    scorer = D1Scorer(
        model=model, question=question, evidence=evidence, base_url=base_url, http=http
    )
    config = dict(
        model=model,
        base_url=base_url,
        question=question,
        arm=arm,
        decoder="lower-median-strict-survival-gt-0.5-v1",
        runtime=runtime or {},
        vocabulary_sha256=_sha256(Path(vocabulary_csv)),
        package_manifest_sha256=_sha256(Path(package_dir) / "manifest.json"),
        collector_sha256=_sha256(Path(__file__)),
        stop_on_failure=True,
    )
    return run_campaign(
        items, scorer, output_dir, config=config, retry_failed=retry_failed, stop_on_failure=True
    )
