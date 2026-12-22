"""Audit-only proposal for a single frozen Nemotron batch. No write mode."""

import hashlib
import json
from pathlib import Path
import runpy
import sys
from classificator.evaluation.dataset import _sha256

HERE = Path(__file__).resolve().parent
PACKAGE = "7559c3a3382f1b9fbd1a01fe1c7636c5f06bffc55857760bff5128c3b2a127f1"
REQUIRED = frozenset("""
role executor_memberships executor_schema executor_no_sequence executor_words
executor_contract executor_ledger executor_human_ledger executor_human_installation
executor_installation_receipt engine no_rules policies triggers words_security
api_roles_denied new_tables_no_hooks no_null_identity receipt receipt_count
snapshot revision_epoch read_only tls_verify_full identity
""".split())


def assess(report, checks):
    before, after = report["previous"], report["quality"]
    matches = (
        report["policy"] == "hold55-v1"
        and report["mode"] == "audit"
        and report["upload_authorized"] is False
        and report["ready_to_apply"] is False
        and report["approval"] == "pending"
        and report["delta_ids"] == {"2": 1690, "3": 607, "5": 1599}
        and report["delta_forms"] == {"2": 1594, "3": 577, "5": 1549}
        and report["totals"]
        == {
            "inventory": {"ids": 77698, "forms": 75147},
            "apply": {"ids": 3896, "forms": 3720},
            "rollback": {"ids": 3896, "forms": 3720},
            "held": {"ids": 58, "forms": 55},
            "human_guards": {"ids": 233, "forms": 200},
        }
        and after["l1_jaccard"] == 1
        and after["l1_candidate_size"] == before["l1_candidate_size"] == 978
        and after["anchor_precision"] == before["anchor_precision"] == 72 / 876
        and after["anchor_recall"] == before["anchor_recall"] == 72 / 128
    )
    return dict(
        policy="nemotron-l2-l5-audit-v1",
        package=PACKAGE,
        scope_matches=matches,
        preflight_matches=checks.keys() == REQUIRED
        and all(v is True for v in checks.values()),
        failed_checks=sorted(k for k in REQUIRED if checks.get(k) is not True),
        legacy_passed=after["passed"],
        approval="pending",
        upload_authorized=False,
        executor_compatible=False,
        population_accuracy="unknown",
    )


def audit(package, folder):
    verify = runpy.run_path(str(HERE / "verify.py"))["verify"]
    verify(package, folder / "live.csv", PACKAGE)
    live = json.loads((folder / "preflight.json").read_text())
    snapshot_hash = json.loads((package / "manifest.json").read_text())["inputs"][
        "snapshot.csv"
    ]
    raw = live["checks"]
    if raw.keys() != REQUIRED - {
        "snapshot",
        "receipt_count",
        "read_only",
        "tls_verify_full",
    }:
        raise ValueError("Unexpected preflight fields")
    if _sha256(package / "report.json") != _sha256(HERE / "report.json"):
        raise ValueError("Report differs from reviewed proposal")
    checks = dict(
        raw,
        revision_epoch=raw["revision_epoch"] is True
        and hashlib.sha256(live["epoch"].encode()).hexdigest()
        == "6f7c230fd3c22353e077d0013a55b022f3853a016a77b295d93494cf2fc300ff",
        snapshot=live["rows"] == 77698 and live["digest"] == snapshot_hash,
        receipt_count=type(live["receipt_count"]) is int and live["receipt_count"] == 1,
        read_only=live["read_only"],
        tls_verify_full=live["tls_verify_full"],
    )
    report = json.loads((package / "report.json").read_text())
    if _sha256(package / "manifest.json") != PACKAGE:
        raise ValueError("Package changed")
    result = assess(report, checks)
    result["observed_at"] = live["timestamp"]
    with (folder / "assessment.json").open("x") as stream:
        json.dump(result, stream, indent=2)
    print(result)
    if not result["scope_matches"] or not result["preflight_matches"]:
        raise SystemExit("Blocked by drift")


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
