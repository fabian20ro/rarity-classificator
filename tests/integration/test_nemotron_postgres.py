"""Private archive opt-in. No production connection parameters."""

import os
from pathlib import Path

import pytest

from classificator import nemotron_executor as executor

pytestmark = pytest.mark.skipif(
    "NEMOTRON_ARCHIVE" not in os.environ, reason="Private frozen archive required"
)


@pytest.fixture
def batch():
    archive = Path(os.environ["NEMOTRON_ARCHIVE"])
    return (
        archive / "nemotron-batch-2026-12-22/package",
        archive / "automatic-production-apply-2026-11-07/after/snapshot.csv",
    )


def test_preview(batch, tmp_path):
    result = executor.run(*batch, tmp_path / "preview")
    assert result["status"] == "dry_run"
    assert result["changes"] == 3896
    assert result["legacy_passed"] is False


@pytest.mark.parametrize("conflict", [False, True])
def test_full_rehearsal(batch, tmp_path, conflict):
    import csv

    import psycopg

    from classificator.automatic_promotion_postgres import PostgresAutomaticStore
    from tests.postgres_harness import isolated_postgres

    with isolated_postgres() as server:
        dsn = seed(server, batch)
        store = PostgresAutomaticStore(dsn)

        def snapshot():
            with store.transaction() as tx:
                return {r["word_id"]: r for r in tx.snapshot()}

        with store.transaction() as tx:
            epoch = tx.version_contract["epoch"]
        before = snapshot()

        def execute(action, name):
            return executor.run(
                *batch,
                tmp_path / name,
                action=action,
                store=store,
                confirm_package=executor.PACKAGE,
                expected_epoch=epoch,
            )

        with pytest.raises(ValueError, match="committed apply receipt"):
            execute("rollback", "premature")
        if not conflict:
            with psycopg.connect(dsn) as conn:
                conn.execute(
                    "ALTER TABLE classificator_private.automatic_promotion_receipts ADD CONSTRAINT forced_failure CHECK (false)"
                )
            with pytest.raises(psycopg.errors.CheckViolation, match="forced_failure"):
                execute("apply", "failed")
            assert snapshot() == before
            with store.transaction() as tx:
                assert tx.receipt(executor.PACKAGE) is None
            with psycopg.connect(dsn) as conn:
                conn.execute(
                    "ALTER TABLE classificator_private.automatic_promotion_receipts DROP CONSTRAINT forced_failure"
                )
        assert execute("apply", "apply")["status"] == "applied"
        after = snapshot()
        with (batch[0] / "inventory.csv").open(newline="") as stream:
            assert {k: v["rarity_level"] for k, v in after.items()} == {
                r["word_id"]: r["final_level"] for r in csv.DictReader(stream)
            }
        changed = {k for k in before if before[k] != after[k]}
        assert len(changed) == 3896
        assert execute("apply", "retry")["status"] == "already_applied"
        if conflict:
            with psycopg.connect(dsn) as conn:
                conn.execute(
                    "UPDATE public.words SET rarity_level=rarity_level WHERE id=%s",
                    (int(min(changed)),),
                )
            drift = snapshot()
            assert drift != after
            with pytest.raises(ValueError, match="revision conflict"):
                execute("rollback", "stale")
            assert snapshot() == drift
            with store.transaction() as tx:
                assert tx.receipt(executor.PACKAGE)["state"] == "applied"
            return
        assert execute("rollback", "rollback")["status"] == "rolled_back"
        restored = snapshot()
        for k, r in before.items():
            assert restored[k] == dict(r, version=restored[k]["version"])
            if k in changed:
                assert (
                    int(restored[k]["version"])
                    > int(after[k]["version"])
                    > int(r["version"])
                )
            else:
                assert restored[k] == r
        assert execute("rollback", "retry_inverse")["status"] == "already_rolled_back"
        with pytest.raises(ValueError, match="Rolled-back"):
            execute("apply", "reapply")


def test_refuse_non_fixture_before_connecting(batch, tmp_path):
    from classificator.automatic_promotion_postgres import PostgresAutomaticStore

    with pytest.raises(ValueError, match="Owned test server"):
        executor.run(
            *batch,
            tmp_path / "blocked",
            action="apply",
            store=PostgresAutomaticStore("host=unreachable.invalid"),
            confirm_package=executor.PACKAGE,
            expected_epoch="fixture",
        )


def test_refuse_snapshot_aliasing_inventory(batch, tmp_path):
    with pytest.raises(ValueError, match="snapshot"):
        executor.run(batch[0], batch[0] / "inventory.csv", tmp_path / "alias")


def test_production_preview_uses_only_archived_evidence(tmp_path):
    from classificator.nemotron_production import run_production

    result = run_production(Path(os.environ["NEMOTRON_ARCHIVE"]), tmp_path / "audit")
    assert result["status"] == "dry_run"
    assert result["changes"] == 3896


def seed(server, batch):
    import csv

    import psycopg

    from tests.postgres_harness import ROOT

    assert os.environ["HUMAN_PG_ENGINE"] == "orioledb"
    with batch[1].open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    dsn = server.database()
    server.seed(dsn, rows, revisions=False)
    with psycopg.connect(dsn, autocommit=True) as conn:
        conn.execute(
            "CREATE TEMP TABLE seed_versions(id bigint PRIMARY KEY, rev bigint) USING heap"
        )
        with conn.cursor().copy("COPY seed_versions FROM STDIN") as copy:
            for r in rows:
                copy.write_row((r["word_id"], r["version"]))
        # Seed archived versions before installing the normal revision trigger.
        sql = (ROOT / "docs/sql/2026-11-03-human-row-revisions.sql").read_text()
        sql = sql.replace("UPDATE public.words SET classificator_revision = 0;", "")
        sql = sql.replace(
            "CREATE TRIGGER",
            """UPDATE public.words w SET classificator_revision=s.rev FROM seed_versions s WHERE s.id=w.id;
        SELECT setval('classificator_private.words_revision_seq', max(rev)) FROM seed_versions;
        CREATE TRIGGER""",
        )
        conn.execute(sql)
        conn.execute(
            (ROOT / "docs/sql/2026-11-06-automatic-promotion-receipts.sql").read_text()
        )
    return dsn


def tls(server, path):
    import subprocess

    from tests.postgres_harness import docker

    cert = path / "server.crt"
    key = path / "server.key"
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-days",
            "1",
            "-subj",
            "/CN=127.0.0.1",
            "-addext",
            "subjectAltName=IP:127.0.0.1",
            "-keyout",
            str(key),
            "-out",
            str(cert),
        ],
        check=True,
        stderr=subprocess.PIPE,
    )
    for f in (cert, key):
        docker("cp", str(f), server.name + ":/var/lib/postgresql/data/" + f.name)
    key.unlink()
    docker(
        "exec",
        server.name,
        "sh",
        "-c",
        'cd /var/lib/postgresql/data && chown postgres:postgres server.* && chmod 600 server.key && echo "ssl=on" >> postgresql.conf',
    )
    server.restart()
    return cert


def test_production_transaction(batch, tmp_path, monkeypatch):
    import psycopg
    from psycopg.conninfo import make_conninfo

    from classificator import nemotron_production as prod
    from classificator.automatic_installation_checks import ROLE, STATE
    from classificator.automatic_promotion_postgres import PostgresAutomaticStore
    from tests.postgres_harness import isolated_postgres

    with isolated_postgres() as server:
        cert = tls(server, tmp_path)
        admin = seed(server, batch)
        password = server.options["password"]
        previous = {
            "package_id": "a" * 64,
            "state": "applied",
            "version": "automatic-promotion-flow-v1",
            "approval_sha256": "b" * 64,
            "apply_txid": 1,
            "changes": [],
            "post_versions": {},
            "row_version_contract": {},
            "quality": {},
        }
        with psycopg.connect(admin, autocommit=True) as c:
            c.execute(f"""
            CREATE ROLE postgres;
            CREATE ROLE {ROLE} LOGIN NOINHERIT BYPASSRLS PASSWORD '{password}';
            CREATE TABLE classificator_private.installation_receipt(singleton boolean);
            CREATE TABLE classificator_private.automatic_installation_receipt(singleton boolean);
            ALTER TABLE classificator_private.automatic_promotion_receipts OWNER TO postgres;
            ALTER TABLE classificator_private.automatic_installation_receipt OWNER TO postgres;
            ALTER TABLE public.words ADD COLUMN memo text DEFAULT 'fixed';
            ALTER TABLE public.words ENABLE ROW LEVEL SECURITY;
            GRANT USAGE ON SCHEMA public,classificator_private TO {ROLE};
            GRANT SELECT,UPDATE ON public.words TO {ROLE};
            GRANT SELECT ON classificator_private.words_revision_contract TO {ROLE};
            GRANT SELECT,INSERT,UPDATE ON classificator_private.automatic_promotion_receipts TO {ROLE};
            """)
            c.execute(
                "INSERT INTO classificator_private.automatic_promotion_receipts VALUES (%s,%s)",
                (previous["package_id"], psycopg.types.json.Jsonb(previous)),
            )
            c.execute("SET search_path=pg_catalog")
            state = {
                k: c.execute("SELECT " + expr).fetchone()[0]
                for k, expr in STATE.items()
            }
        dsn = make_conninfo(
            admin, user=ROLE, sslmode="verify-full", sslrootcert=str(cert)
        )
        with PostgresAutomaticStore(admin).transaction() as tx:
            before = tx.snapshot()
        fingerprints = {r["word_id"]: r["other_columns_sha256"] for r in before}
        monkeypatch.setattr(
            prod,
            "AUTHORIZATIONS",
            {"apply": executor.PACKAGE, "rollback": executor.PACKAGE},
        )
        monkeypatch.setattr(
            prod, "_deployment", lambda archive: (dsn, state, previous, fingerprints)
        )

        def execute(action, name):
            return prod.run_production(
                Path(os.environ["NEMOTRON_ARCHIVE"]),
                tmp_path / name,
                action=action,
                confirm_package=executor.PACKAGE,
            )

        with psycopg.connect(admin, autocommit=True) as c:
            for check, break_sql, repair_sql in [
                (
                    "column_grants",
                    f"GRANT SELECT(singleton) ON classificator_private.installation_receipt TO {ROLE}",
                    f"REVOKE SELECT(singleton) ON classificator_private.installation_receipt FROM {ROLE}",
                ),
                (
                    "epoch",
                    "UPDATE classificator_private.words_revision_contract SET epoch=gen_random_uuid()",
                    f"UPDATE classificator_private.words_revision_contract SET epoch='{state['epoch'][0]}'",
                ),
                (
                    "grant_options",
                    f"GRANT UPDATE ON public.words TO {ROLE} WITH GRANT OPTION",
                    f"REVOKE GRANT OPTION FOR UPDATE ON public.words FROM {ROLE}",
                ),
                (
                    "role",
                    f"ALTER ROLE {ROLE} CREATEDB",
                    f"ALTER ROLE {ROLE} NOCREATEDB",
                ),
                (
                    "executor_words",
                    f"GRANT DELETE ON public.words TO {ROLE}",
                    f"REVOKE DELETE ON public.words FROM {ROLE}",
                ),
                (
                    "words_security",
                    "ALTER TABLE public.words DISABLE ROW LEVEL SECURITY",
                    "ALTER TABLE public.words ENABLE ROW LEVEL SECURITY",
                ),
                (
                    "policies",
                    "CREATE POLICY unexpected ON public.words USING (true)",
                    "DROP POLICY unexpected ON public.words",
                ),
                (
                    "triggers",
                    "CREATE TRIGGER unexpected AFTER UPDATE ON public.words FOR EACH ROW EXECUTE FUNCTION classificator_private.assign_word_revision()",
                    "DROP TRIGGER unexpected ON public.words",
                ),
                (
                    "ledger",
                    "UPDATE classificator_private.automatic_promotion_receipts SET receipt=receipt || '{\"extra\":true}'::jsonb",
                    "UPDATE classificator_private.automatic_promotion_receipts SET receipt=receipt-'extra'",
                ),
            ]:
                c.execute(break_sql)
                with pytest.raises(ValueError, match=check):
                    execute("apply", check)
                c.execute(repair_sql)
        with PostgresAutomaticStore(admin).transaction() as tx:
            assert tx.receipt(executor.PACKAGE) is None
            assert tx.snapshot() == before
        with psycopg.connect(admin, autocommit=True) as c:
            c.execute("ALTER TABLE public.words ADD COLUMN unexpected text")
            with pytest.raises(ValueError, match="fingerprint"):
                execute("apply", "unexpected_column")
            c.execute("ALTER TABLE public.words DROP COLUMN unexpected")
        with psycopg.connect(admin, autocommit=True) as c:

            with pytest.raises(ValueError, match="TLS"):
                secure = dsn
                dsn = make_conninfo(admin, user=ROLE, sslmode="disable")
                execute("apply", "plain")
            dsn = secure
            # Induce a prior ledger mutation on the final write, after the initial checks.
            c.execute(
                """CREATE FUNCTION public.disturb_prior(k text) RETURNS boolean
              LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
              BEGIN
                IF k NOT LIKE 'aaa%' THEN
                  UPDATE classificator_private.automatic_promotion_receipts
                    SET receipt=receipt || '{"unexpected":true}'::jsonb WHERE package_id LIKE 'aaa%';
                END IF;
                RETURN true;
              END $$;
              ALTER TABLE classificator_private.automatic_promotion_receipts
              ADD CONSTRAINT late_drift CHECK (public.disturb_prior(package_id)) NOT VALID"""
            )
            with pytest.raises(ValueError, match="ledger drift"):
                execute("apply", "late")
            c.execute(
                "ALTER TABLE classificator_private.automatic_promotion_receipts DROP CONSTRAINT late_drift"
            )
        with PostgresAutomaticStore(admin).transaction() as tx:
            assert tx.receipt(previous["package_id"]) == previous
            assert tx.receipt(executor.PACKAGE) is None
            assert tx.snapshot() == before
        assert execute("apply", "apply")["status"] == "applied"
        with PostgresAutomaticStore(admin).transaction() as tx:
            after = tx.snapshot()
            assert len(tx.receipt(executor.PACKAGE)["post_versions"]) == 3896
        import csv

        with (batch[0] / "inventory.csv").open(newline="") as stream:
            assert {r["word_id"]: r["rarity_level"] for r in after} == {
                r["word_id"]: r["final_level"] for r in csv.DictReader(stream)
            }
        assert execute("apply", "retry")["status"] == "already_applied"
        with psycopg.connect(admin, autocommit=True) as c:
            c.execute("ALTER TABLE public.words DISABLE ROW LEVEL SECURITY")
            with pytest.raises(ValueError, match="words_security"):
                execute("rollback", "unsafe_rollback")
            c.execute("ALTER TABLE public.words ENABLE ROW LEVEL SECURITY")
        assert execute("rollback", "rollback")["status"] == "rolled_back"
        with PostgresAutomaticStore(admin).transaction() as tx:
            restored = tx.snapshot()
            assert tx.receipt(previous["package_id"]) == previous
        assert len(restored) == 77698
        assert sum(a != b for a, b in zip(before, restored, strict=True)) == 3896
        assert all(
            dict(a, version=b["version"]) == b
            for a, b in zip(before, restored, strict=True)
        )
