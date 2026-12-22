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
    from tests.postgres_harness import isolated_postgres, ROOT
    from classificator.automatic_promotion_postgres import PostgresAutomaticStore

    assert os.environ["HUMAN_PG_ENGINE"] == "orioledb"
    with batch[1].open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    with isolated_postgres() as server:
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
                (
                    ROOT / "docs/sql/2026-11-06-automatic-promotion-receipts.sql"
                ).read_text()
            )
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
