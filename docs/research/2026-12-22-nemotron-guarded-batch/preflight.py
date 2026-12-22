"""Dedicated TLS service, repeatable READ ONLY snapshot, private output only."""

import os
import json
import csv
import hashlib
import stat
import sys
from pathlib import Path
import psycopg
from classificator.automatic_installation_checks import deployment_checks
from classificator.human_correction_postgres import _revision_epoch

if not __debug__:
    raise RuntimeError("Run with assertions enabled")


def checked(root, path, h):
    b = (root / path).read_bytes()
    assert hashlib.sha256(b).hexdigest() == h
    return json.loads(b)


def observe(c, cap, receipt, checks, names):
    assert c.pgconn.ssl_in_use and c.info.get_parameters()["sslmode"] == "verify-full"
    c.execute("BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY")
    try:
        c.execute("SET LOCAL statement_timeout='45s'")
        c.execute("SET LOCAL lock_timeout='2s'")
        c.execute("SET LOCAL row_security=off")
        who = c.execute(
            "SELECT current_user,session_user,current_setting('transaction_read_only'),clock_timestamp()"
        ).fetchone()
        assert who[:3] == (
            "classificator_automatic_executor",
            "classificator_automatic_executor",
            "on",
        )
        epoch = _revision_epoch(c)
        assert epoch == receipt["row_version_contract"]["epoch"] == cap["epoch"][0]
        flags = {
            "identity": True,
            "revision_epoch": True,
            "role": c.execute(
                "SELECT rolcanlogin AND rolbypassrls AND NOT rolsuper AND NOT rolinherit AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolreplication FROM pg_roles WHERE rolname=current_user"
            ).fetchone()[0],
        }
        for k in names:
            flags[k] = c.execute("SELECT " + checks[k]).fetchone()[0]
        flags["receipt"] = c.execute(
            "SELECT receipt FROM classificator_private.automatic_promotion_receipts WHERE package_id=%s",
            (receipt["package_id"],),
        ).fetchone() == (receipt,)
        count = c.execute(
            "SELECT count(*) FROM classificator_private.automatic_promotion_receipts"
        ).fetchone()[0]
        rows = c.execute(
            """SELECT id::text,word,type,rarity_level::text,classificator_revision::text,
    encode(sha256(convert_to((to_jsonb(w)-ARRAY['rarity_level','classificator_revision'])::text,'UTF8')),'hex')
    FROM public.words w ORDER BY id"""
        ).fetchall()
    finally:
        c.execute("ROLLBACK")
    return rows, who, epoch, count, flags


def capture(root, out):
    out.mkdir(mode=0o700, exist_ok=False)
    private = root / "private-automatic-executor"
    assert stat.S_IMODE(private.stat().st_mode) == 0o700
    for name in ["pg_service.conf", "pgpass", "supabase-root.crt"]:
        f = private / name
        assert not f.is_symlink() and stat.S_IMODE(f.stat().st_mode) == 0o600

    cap = checked(
        root,
        "automatic-installation-2026-11-07/capture.json",
        "6feda09e6250c675f07a22d00afe5d116f4a9b1935710e45e14c2e804905c9da",
    )["state"]
    receipt = checked(
        root,
        "automatic-production-apply-2026-11-07/apply/receipt.json",
        "258e72ad88e3def369906b9d7e9f173bf1ba4811c6d453d51480b90807e0b0a9",
    )
    checks = deployment_checks(cap)[1]
    names = [
        k for k in checks if k.startswith("executor_") and k != "executor_disabled"
    ] + [
        "engine",
        "no_rules",
        "policies",
        "triggers",
        "words_security",
        "api_roles_denied",
        "new_tables_no_hooks",
        "no_null_identity",
    ]
    os.environ["PGSERVICEFILE"] = str(private / "pg_service.conf")
    with psycopg.connect(
        "service=automatic_promotion", autocommit=True, connect_timeout=12
    ) as c:
        rows, who, epoch, count, flags = observe(c, cap, receipt, checks, names)
    with (out / "live.csv").open("x", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "word_id",
                "word",
                "type",
                "rarity_level",
                "version",
                "other_columns_sha256",
            ]
        )
        w.writerows(rows)
    report = dict(
        timestamp=who[3].isoformat(),
        epoch=epoch,
        read_only=True,
        tls_verify_full=True,
        receipt_count=count,
        checks=flags,
        rows=len(rows),
        digest=hashlib.sha256((out / "live.csv").read_bytes()).hexdigest(),
    )
    (out / "preflight.json").write_text(json.dumps(report, indent=2))
    print("Read-only observations saved", len(rows), "rows")


if __name__ == "__main__":
    capture(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
