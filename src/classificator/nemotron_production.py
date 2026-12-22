"""Production entry point. Policy approval never authorizes an operation."""

import csv
import hashlib
import json
import os
import stat
from configparser import ConfigParser
from contextlib import contextmanager

from .automatic_installation_checks import ROLE, deployment_checks
from .automatic_promotion_postgres import PostgresAutomaticStore
from .human_correction_postgres import _revision_epoch
from .nemotron_executor import APPROVAL, APPROVAL_HASH, PACKAGE, _run, run

# Only a separately reviewed action record may be pinned here.
AUTHORIZATIONS = {}


def run_production(archive, out, *, action="dry-run", confirm_package=None):
    if action != "dry-run" and (
        action not in ("apply", "rollback")
        or confirm_package != PACKAGE
        or AUTHORIZATIONS.get(action) != PACKAGE
    ):
        raise ValueError("Missing production authorization")
    package = archive / "nemotron-batch-2026-12-22/package"
    snapshot = archive / "automatic-production-apply-2026-11-07/after/snapshot.csv"
    dsn, state, previous, fingerprints = _deployment(archive)
    if action == "dry-run":
        return run(package, snapshot, out)

    return _run(
        package,
        snapshot,
        out,
        action,
        lambda approval: _GuardedStore(dsn, state, previous, fingerprints),
        confirm_package,
        state["epoch"][0],
    )


class _GuardedStore:
    def __init__(self, dsn, state, previous, fingerprints):
        self.store = PostgresAutomaticStore(dsn)
        self.state = state
        self.previous = previous
        self.fingerprints = fingerprints

    @contextmanager
    def transaction(self):
        with self.store.transaction() as tx:
            tx.conn.execute("SET LOCAL search_path=pg_catalog")
            self.check(tx)
            if {
                r["word_id"]: r["other_columns_sha256"] for r in tx.snapshot()
            } != self.fingerprints:
                raise ValueError("Inventory fingerprint mismatch")
            yield tx
            self.check(tx)

    def check(self, tx):
        c = tx.conn
        if (
            not c.pgconn.ssl_in_use
            or c.info.get_parameters().get("sslmode") != "verify-full"
        ):
            raise ValueError("TLS verify-full required")
        if c.execute("SELECT current_user,session_user").fetchone() != (ROLE, ROLE):
            raise ValueError("Wrong executor role")
        if [_revision_epoch(c)] != self.state["epoch"]:
            raise ValueError("Unexpected revision epoch")
        post = deployment_checks(self.state)[1]
        checks = {
            k: v
            for k, v in post.items()
            if k.startswith("executor_") and k != "executor_disabled"
        }
        for k in (
            "engine",
            "engine_version",
            "words_owner",
            "schema_owner",
            "no_rules",
            "policies",
            "triggers",
            "words_security",
            "api_roles_denied",
            "new_tables_no_hooks",
            "new_tables_private",
            "no_null_identity",
        ):
            checks[k] = post[k]
        checks["column_grants"] = """NOT EXISTS (
            SELECT FROM pg_attribute a CROSS JOIN LATERAL aclexplode(a.attacl) acl
            WHERE (a.attrelid='public.words'::regclass OR a.attrelid IN
              (SELECT oid FROM pg_class WHERE relnamespace='classificator_private'::regnamespace))
            AND acl.grantee IN (0,current_user::regrole))"""
        checks["grant_options"] = """NOT EXISTS (
            SELECT FROM pg_class c CROSS JOIN LATERAL aclexplode(c.relacl) acl
            WHERE (c.oid='public.words'::regclass OR c.relnamespace='classificator_private'::regnamespace)
            AND acl.grantee=current_user::regrole AND acl.is_grantable)"""
        checks["role"] = (
            "(SELECT rolcanlogin AND rolbypassrls AND NOT rolsuper AND NOT rolinherit AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolreplication FROM pg_roles WHERE rolname=current_user)"
        )
        result = c.execute(
            "SELECT " + ",".join("(" + expr + ")" for expr in checks.values())
        ).fetchone()
        failures = [k for k, ok in zip(checks, result, strict=True) if ok is not True]
        if failures:
            raise ValueError("Deployment drift: " + ", ".join(failures))
        ids = {
            r[0]
            for r in c.execute(
                "SELECT package_id FROM classificator_private.automatic_promotion_receipts"
            )
        }
        prior = self.previous["package_id"]
        if ids - {PACKAGE} != {prior} or tx.receipt(prior) != self.previous:
            raise ValueError("Automatic ledger drift")


def _pinned(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("Untrusted " + path.name)
    return data


def _deployment(archive):
    state = json.loads(
        _pinned(
            archive / "automatic-installation-2026-11-07/capture.json",
            "6feda09e6250c675f07a22d00afe5d116f4a9b1935710e45e14c2e804905c9da",
        )
    )["state"]
    original = archive / "automatic-production-apply-2026-11-07"
    previous = json.loads(
        _pinned(
            original / "apply/receipt.json",
            "258e72ad88e3def369906b9d7e9f173bf1ba4811c6d453d51480b90807e0b0a9",
        )
    )
    approval = json.loads(_pinned(APPROVAL, APPROVAL_HASH))
    epoch = previous["row_version_contract"]["epoch"]
    if (
        state["epoch"] != [epoch]
        or hashlib.sha256(epoch.encode()).hexdigest() != approval["epoch_sha256"]
    ):
        raise ValueError("Unexpected deployment epoch")
    snapshot = _pinned(
        original / "after/snapshot.csv",
        "4fcd40e461015e270fa812d0323cafd2978747b3324b6306ad69202f437d8578",
    )
    fingerprints = {
        r["word_id"]: r["other_columns_sha256"]
        for r in csv.DictReader(snapshot.decode().splitlines())
    }
    return (
        _service(archive / "private-automatic-executor"),
        state,
        previous,
        fingerprints,
    )


def _service(private):
    from psycopg.conninfo import make_conninfo

    for p in (
        private,
        private / "pg_service.conf",
        private / "pgpass",
        private / "supabase-root.crt",
    ):
        info = p.lstat()
        if (
            info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) != (0o700 if p == private else 0o600)
            or not (
                stat.S_ISDIR(info.st_mode)
                if p == private
                else stat.S_ISREG(info.st_mode)
            )
        ):
            raise ValueError("Unsafe executor files")
    _pinned(
        private / "supabase-root.crt",
        "700723581420dd1ac98fd7e9ac529f0ef210eadcaf87fc868a3ad7d114c2f3b7",
    )
    config = ConfigParser(interpolation=None)
    config.read_string(
        _pinned(
            private / "pg_service.conf",
            "7490c8b82ed821c0b164d6784fb2a8c804946e0975edff55e8d1042a67e78f7b",
        ).decode()
    )
    params = dict(config["automatic_promotion"])
    if any(
        os.getenv(k) for k in ("PGSERVICE", "PGHOSTADDR", "PGOPTIONS", "PGPASSWORD")
    ):
        raise ValueError("Conflicting database environment")
    return make_conninfo(**params)
