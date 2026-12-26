"""Public LOC6 boundaries. A fresh socket-only cluster, never a supplied DSN."""

import csv
import os
import subprocess
import tempfile
from pathlib import Path

import psycopg
import pytest

from classificator.word_store import WordStore


@pytest.fixture(scope="module")
def server():
    if not os.getenv("LOC6_PGBIN"):
        pytest.skip("Set LOC6_PGBIN to PostgreSQL >=15 binaries")
    binaries = Path(os.environ["LOC6_PGBIN"]).resolve()
    with tempfile.TemporaryDirectory(dir="/tmp") as root:
        data = Path(root) / "data"
        ctl = [binaries / "pg_ctl", "-D", data, "-w"]
        subprocess.run(
            [
                binaries / "initdb",
                "-D",
                data,
                "-U",
                "postgres",
                "-E",
                "UTF8",
                "--no-locale",
                "-A",
                "trust",
            ],
            check=True,
        )
        subprocess.run(
            [
                *ctl,
                "-l",
                Path(root) / "log",
                "-o",
                f"-k {root} -c listen_addresses=",
                "start",
            ],
            check=True,
        )
        try:
            yield f"host={root} user=postgres dbname=postgres"
        finally:
            subprocess.run([*ctl, "stop"], check=True)


@pytest.fixture
def db(server):
    import uuid

    name = "test_" + uuid.uuid4().hex
    with psycopg.connect(server, autocommit=True) as conn:
        conn.execute(f"CREATE DATABASE {name}")
    dsn = server + " dbname=" + name
    with psycopg.connect(dsn, autocommit=True) as conn:
        conn.execute("""
        CREATE TABLE public.words(id serial primary key,word text,type text,gender text,rarity_level int default 4);
        INSERT INTO words(word,type) VALUES ('vechi','A'),('barem','N');
        CREATE SCHEMA loc_private;
        CREATE TABLE loc_private.loc6_added_ids(id bigint primary key);
        CREATE VIEW public.loc_words AS SELECT id,word,type,gender,rarity_level FROM words WHERE id<>1;
        CREATE VIEW public.generation_words AS SELECT * FROM loc_words WHERE false;
        """)
        yield conn, dsn


def test_normal_export_keeps_active_ids_even_outside_generation(db):
    conn, dsn = db
    conn.execute("INSERT INTO words(word,type) VALUES ('barem','N')")
    store = WordStore(dsn, db_user="postgres", db_password="")
    assert [r.word_id for r in store.fetch_all_words()] == [2, 3]
    assert [r.word_id for r in store.fetch_all_word_levels()] == [2, 3]


def test_old_campaign_cannot_write_after_activation(db):
    conn, dsn = db
    store = WordStore(dsn, db_user="postgres", db_password="")
    with pytest.raises(RuntimeError, match="LOC6"):
        store.update_rarity_levels_chunked(
            {2: 1}, expected={r.word_id: r for r in store.fetch_all_word_levels()}
        )
    assert conn.execute("select rarity_level from words where id=2").fetchone() == (4,)


def activate(conn):
    sql = Path("docs/sql")
    for pattern in ["*human-correction*.sql", "*row-revisions.sql", "*loc6*.sql"]:
        conn.execute(next(sql.glob(pattern)).read_text())


def test_export_requires_matching_insert_provenance(db, tmp_path):
    from classificator.loc6 import export

    conn, dsn = db
    conn.execute("insert into loc_private.loc6_added_ids values (1),(2)")
    activate(conn)
    conn.execute("""with added as (insert into words(word,type) values
    ('barem','N'),('barem','N'),('alt','A') returning id)
    insert into loc_private.loc6_added_ids select id from added""")
    conn.execute("update words set rarity_level=4 where id=5")
    export(dsn, tmp_path)
    assert (tmp_path / "pending.csv").read_text().splitlines() == [
        "word_id,word,type",
        "3,barem,N",
        "4,barem,N",
    ]
    with (tmp_path / "inventory.csv").open() as f:
        assert [r["status"] for r in csv.DictReader(f)] == [
            "inactive",
            "unknown",
            "pending",
            "pending",
            "unknown",
        ]


def test_resume_offline_scoring_by_id_and_reject_tampering(tmp_path):
    from classificator.loc6 import score

    (tmp_path / "pending.csv").write_text(
        "word_id,word,type\n11,barem,N\n12,barem,N\n13,zzzxxyyy,N\n"
    )
    score(tmp_path)
    path = tmp_path / "scored/scores.csv"
    with path.open() as f:
        rows = list(csv.DictReader(f))
    assert [r["word_id"] for r in rows] == ["11", "12", "13"]
    assert rows[-1]["rarity_level"] == "4"
    stamp = path.stat().st_mtime_ns
    score(tmp_path)
    assert path.stat().st_mtime_ns == stamp
    path.write_text("broken")
    with pytest.raises(ValueError, match="integrity"):
        score(tmp_path)


def campaign(db, root):
    from classificator.loc6 import export, score

    conn, dsn = db
    activate(conn)
    conn.execute("""with added as (insert into words(word,type) values
    ('om','N'),('zzzxxyyy','N') returning id)
    insert into loc_private.loc6_added_ids select id from added""")
    export(dsn, root)
    score(root)


def test_combined_and_incremental_audits_block_unapproved_quality(db, tmp_path):
    from classificator.loc6 import validate

    campaign(db, tmp_path)
    report = validate(tmp_path)
    assert report["batch"]["distribution"][4] == 1
    assert report["active"]["total_rows"] == 3
    assert report["active"]["l1_jaccard"] == 0
    assert not report["passed"]
    assert report["active"]["anchor_recall"] < 0.01
    assert len(report["package"]) == 64


def test_dry_run_and_quality_refusal(db, tmp_path):
    from classificator.loc6 import execute, validate

    campaign(db, tmp_path)
    report = validate(tmp_path)
    assert execute(db[1], tmp_path, "dry-run") == report
    with pytest.raises(ValueError, match="quality"):
        execute(db[1], tmp_path, "apply", report["package"])
    db[0].execute("UPDATE words SET rarity_level=rarity_level WHERE id=1")
    with pytest.raises(ValueError, match="snapshot"):
        execute(db[1], tmp_path, "dry-run")


def passing_campaign(db, root, monkeypatch):
    # A one-anchor synthetic vocabulary. All three thresholds stay at production values.
    from classificator import loc6

    anchor = root / "anchor.txt"
    anchor.write_text("om\n")
    monkeypatch.setattr(loc6, "ANCHORS", anchor)
    conn, dsn = db
    activate(conn)
    conn.execute("""with added as (insert into words(word,type,rarity_level) values
    ('om','N',1),('frate','N',4),('zzzxxyyy','N',4) returning id)
    insert into loc_private.loc6_added_ids select id from added""")
    loc6.export(dsn, root)
    return loc6.validate(root)["package"]


def test_approved_partial_is_idempotent_including_unchanged_four(
    db, tmp_path, monkeypatch
):
    from classificator.loc6 import execute, export

    conn, dsn = db
    package = passing_campaign(db, tmp_path, monkeypatch)
    with pytest.raises(ValueError, match="approval"):
        execute(dsn, tmp_path, "apply", "0" * 64)
    assert execute(dsn, tmp_path, "apply", package) == "applied"
    assert execute(dsn, tmp_path, "apply", package) == "applied"
    export(dsn, tmp_path / "next")
    assert (tmp_path / "next/pending.csv").read_text() == "word_id,word,type\n"
    with (tmp_path / "next/inventory.csv").open() as f:
        after = list(csv.DictReader(f))
    with (tmp_path / "inventory.csv").open() as f:
        before = list(csv.DictReader(f))
    assert after[:2] == before[:2]
    assert [r["rarity_level"] for r in after[2:]] == ["1", "2", "4"]
    assert (
        after[-1]["status"] == "classified"
        and after[-1]["revision"] == before[-1]["revision"]
    )


def test_rollback_restores_only_batch_and_records_fresh_revisions(
    db, tmp_path, monkeypatch
):
    from classificator.loc6 import execute, export

    conn, dsn = db
    package = passing_campaign(db, tmp_path, monkeypatch)
    execute(dsn, tmp_path, "apply", package)
    for _ in range(2):
        assert execute(dsn, tmp_path, "rollback", package) == "rolled_back"
    export(dsn, tmp_path / "again")
    assert (tmp_path / "again/pending.csv").read_bytes() == (
        tmp_path / "pending.csv"
    ).read_bytes()
    assert conn.execute("select rarity_level from words order by id").fetchall() == [
        (4,),
        (4,),
        (1,),
        (4,),
        (4,),
    ]
    with pytest.raises(ValueError, match="receipt"):
        execute(dsn, tmp_path, "apply", package)


def test_snapshot_bound_resume_and_stale_apply(db, tmp_path, monkeypatch):
    from classificator.loc6 import execute, export

    conn, dsn = db
    package = passing_campaign(db, tmp_path, monkeypatch)
    export(dsn, tmp_path)
    conn.execute("update words set rarity_level=5 where id=4")
    with pytest.raises(ValueError, match="snapshot"):
        execute(dsn, tmp_path, "apply", package)
    with pytest.raises(ValueError, match="snapshot"):
        export(dsn, tmp_path)


def test_late_cohort_registration_does_not_certify_an_old_four(db, tmp_path):
    from classificator.loc6 import export

    conn, dsn = db
    activate(conn)
    with conn.transaction():
        conn.execute("UPDATE words SET rarity_level=4 WHERE id=2")
        conn.execute("INSERT INTO loc_private.loc6_added_ids VALUES(2)")
    export(dsn, tmp_path)
    assert "unknown" in (tmp_path / "inventory.csv").read_text()


def test_interrupted_publish_can_resume_and_manifest_is_verified(tmp_path):
    from classificator.loc6 import score

    (tmp_path / "pending.csv").write_text("word_id,word,type\n11,barem,N\n")
    (tmp_path / "interrupted.tmp").write_text("incomplete")
    score(tmp_path)
    manifest = tmp_path / "scored/manifest.json"
    manifest.write_text("{}")
    with pytest.raises(ValueError, match="integrity"):
        score(tmp_path)


def test_receipt_failure_aborts_all_updates(db, tmp_path, monkeypatch):
    from classificator.loc6 import execute, export

    conn, dsn = db
    package = passing_campaign(db, tmp_path, monkeypatch)
    conn.execute("""
        CREATE FUNCTION discard() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RETURN NULL; END $$;
        CREATE TRIGGER lost BEFORE INSERT ON classificator_private.loc6_receipts
        FOR EACH ROW EXECUTE FUNCTION discard()
    """)
    with pytest.raises(ValueError, match="receipt"):
        execute(dsn, tmp_path, "apply", package)
    export(dsn, tmp_path)


def test_rollback_detects_concurrent_same_value_write(db, tmp_path, monkeypatch):
    from classificator.loc6 import execute

    conn, dsn = db
    package = passing_campaign(db, tmp_path, monkeypatch)
    execute(dsn, tmp_path, "apply", package)
    conn.execute("UPDATE words SET rarity_level=rarity_level WHERE id=4")
    with pytest.raises(ValueError, match="receipt"):
        execute(dsn, tmp_path, "rollback", package)
    assert conn.execute("SELECT rarity_level FROM words WHERE id=4").fetchone() == (2,)
