"""One accepted Nemotron batch. No DSN lookup or installation."""

import hashlib
import json
from contextlib import contextmanager
from pathlib import Path

from .automatic_promotion_flow import _execute_prepared, _json, _unchanged
from .evaluation.dataset import _read_csv, _sha256

DOCS = Path(__file__).resolve().parents[2] / "docs"
APPROVAL = DOCS / "research/2026-12-22-nemotron-guarded-batch/approval.json"
APPROVAL_HASH = "d7c3d3075553de20f41a68f19305deb4ae289f1d85147c59bc171ab50871e066"

PACKAGE = "7559c3a3382f1b9fbd1a01fe1c7636c5f06bffc55857760bff5128c3b2a127f1"


def run(
    package,
    snapshot,
    out,
    *,
    action="dry-run",
    store=None,
    confirm_package=None,
    expected_epoch=None,
):
    return _run(
        package,
        snapshot,
        out,
        action,
        (lambda approval: _Rehearsal(store, approval)) if store is not None else None,
        confirm_package,
        expected_epoch,
    )


def _run(
    package, snapshot, out, action, store_factory, confirm_package, expected_epoch
):
    if action != "dry-run" and (
        action not in ("apply", "rollback")
        or confirm_package != PACKAGE
        or not expected_epoch
        or store_factory is None
    ):
        raise ValueError(
            "Explicit action, store, package confirmation and epoch required"
        )
    raw = (package / "manifest.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PACKAGE:
        raise ValueError("Unapproved manifest")
    manifest = json.loads(raw)
    if _sha256(snapshot) != manifest["inputs"]["snapshot.csv"]:
        raise ValueError("Unapproved snapshot")
    anchors = DOCS / "rarity-anchor-l1-ro.txt"
    protected = {
        package / "manifest.json": PACKAGE,
        APPROVAL: APPROVAL_HASH,
        snapshot: manifest["inputs"]["snapshot.csv"],
        anchors: manifest["inputs"][anchors.name],
        **{package / name: digest for name, digest in manifest["outputs"].items()},
    }
    _unchanged(protected)
    approval = json.loads(APPROVAL.read_text())
    report = json.loads((package / "report.json").read_text())
    result = dict(
        status="dry_run",
        changes=report["totals"]["apply"]["ids"],
        legacy_passed=report["quality"]["passed"],
    )
    _unchanged(protected)
    out.mkdir(mode=0o700, exist_ok=False)
    _json(out / "approval.json", approval)
    if action != "dry-run":
        forward = [
            dict(
                live_word_id=r["word_id"],
                word=r["word"],
                type=r["type"],
                expected_level=r["expected_level"],
                target_level=r["proposed_level"],
                expected_version=r["expected_version"],
                route="nemotron",
            )
            for r in _read_csv(package / "apply.csv", set())
        ]
        contract = {
            "inputs": {"snapshot": {"path": snapshot}, "anchors": {"path": anchors}}
        }
        _unchanged(protected)
        result.update(
            _execute_prepared(
                APPROVAL,
                approval,
                out,
                action,
                store_factory(approval),
                expected_epoch,
                contract,
                forward,
                protected,
                package / "human_guards.csv",
                check_state=_check_state,
                check_quality=lambda q: _quality(
                    q, report["quality" if action == "apply" else "previous"]
                ),
            )
        )
    _json(out / "result.json", result)
    return result


class _Rehearsal:
    """Only the disposable OrioleDB harness. Never accept the deployment epoch."""

    def __init__(self, store, approval):
        self.store = store
        self.approval = approval

    @contextmanager
    def transaction(self):
        from psycopg.conninfo import conninfo_to_dict

        from .automatic_promotion_postgres import PostgresAutomaticStore

        if type(self.store) is not PostgresAutomaticStore:
            raise ValueError("Owned test server required")
        cfg = conninfo_to_dict(self.store.dsn)
        if (
            cfg.get("host") != "127.0.0.1"
            or not cfg.get("dbname", "").startswith("human_test_")
            or cfg.get("user") != "codex_human_test"
            or "service" in cfg
            or "hostaddr" in cfg
        ):
            raise ValueError("Owned test server required")
        with self.store.transaction() as tx:
            if (
                hashlib.sha256(tx.version_contract["epoch"].encode()).hexdigest()
                == self.approval["epoch_sha256"]
            ):
                raise ValueError("Production epoch excluded")
            yield tx


def _check_state(before, original, action, receipt):
    # The disposable schema contains only id, word and type outside score/revision.
    changes = (
        {}
        if action == "apply"
        else {r["live_word_id"]: r["target_level"] for r in receipt["changes"]}
    )
    for i, r in before.items():
        expected = original[i]
        version = receipt["post_versions"][i] if i in changes else expected["version"]
        if (r["rarity_level"], r["version"]) != (
            changes.get(i, expected["rarity_level"]),
            version,
        ):
            raise ValueError("Nemotron score/revision conflict")


def _quality(quality, expected):
    for actual in quality.values():
        if actual != dict(expected, level_column="rarity_level"):
            raise ValueError("Nemotron quality drift")
