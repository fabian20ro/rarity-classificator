"""LOC 6.0 active inventory and revision-bound incremental classification."""

import csv
import hashlib
import json
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory

import psycopg

from .human_correction_postgres import _revision_epoch
from .run_csv_repository import RunCsvRepository
from .tools.quality_audit import run_quality_audit

FIELDS = (
    "word_id word type gender rarity_level revision identity added status epoch".split()
)


def snapshot(conn):
    epoch = _revision_epoch(conn)
    rows = conn.execute(
        """
    WITH last_event AS (
        SELECT DISTINCT ON (word_id) * FROM classificator_private.loc6_history
        ORDER BY word_id,event DESC
    )
    SELECT w.id,w.word,w.type,coalesce(w.gender,''),w.rarity_level,w.classificator_revision,
       encode(sha256(convert_to(jsonb_build_array(
         to_jsonb(w)-'rarity_level'-'classificator_revision',
         to_jsonb(l)-'rarity_level')::text,'UTF8')),'hex'),
       a.id IS NOT NULL,
       CASE WHEN l.id IS NULL THEN 'inactive'
            WHEN a.id IS NULL THEN 'existing'
            WHEN (h.epoch,h.revision,h.level) IS DISTINCT FROM
                 (%s::uuid,w.classificator_revision,w.rarity_level) THEN 'unknown'
            WHEN h.action='apply' THEN 'classified'
            ELSE 'pending' END, %s::text
    FROM public.words w LEFT JOIN public.loc_words l USING(id)
    LEFT JOIN loc_private.loc6_added_ids a USING(id)
    LEFT JOIN last_event h ON h.word_id=w.id ORDER BY w.id
    """,
        (epoch, epoch),
    ).fetchall()
    if not any(r[-2] != "inactive" for r in rows) or len({r[0] for r in rows}) != len(
        rows
    ):
        raise ValueError("Empty or duplicate LOC6 inventory")
    return [dict(zip(FIELDS, map(str, row), strict=True)) for row in rows]


def write(path, fields, rows):
    with path.open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def export(dsn, root):
    with psycopg.connect(dsn) as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        conn.execute("SET LOCAL row_security=off")
        rows = snapshot(conn)
    root.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp)
        export_files(stage, rows)
        for name in ["inventory.csv", "active.csv", "pending.csv"]:
            target = root / name
            if target.exists():
                if target.read_bytes() != (stage / name).read_bytes():
                    raise ValueError(
                        "Different snapshot. Choose a fresh campaign directory"
                    )
            else:
                target.hardlink_to(stage / name)


def export_files(root, rows):
    write(root / "inventory.csv", FIELDS, rows)
    for name in ("active", "pending"):
        write(
            root / f"{name}.csv",
            FIELDS[:3],
            [
                r
                for r in rows
                if (
                    r["status"] != "inactive"
                    if name == "active"
                    else r["status"] == "pending"
                )
            ],
        )


def read(path):
    with path.open(newline="", encoding="utf8") as f:
        return list(csv.DictReader(f))


MODEL = (
    Path(__file__).resolve().parents[2] / "configs/wordfreq-ro-pilot-2026-10-24.json"
)


def score(root):
    from .evaluation.wordfreq_baseline import score_wordfreq_inventory
    from .evaluation.wordfreq_source import export_wordfreq

    pending = root / "pending.csv"
    dest = root / "scored"
    if not read(pending):
        return []
    with TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp) / "stage"
        stage.mkdir()
        freq = stage / "frequency.csv"
        export_wordfreq(pending, freq)
        score_wordfreq_inventory(pending, freq, MODEL, stage / "result")
        for path in (stage / "result").iterdir():
            path.rename(stage / path.name)
        (stage / "result").rmdir()
        manifest = stage / "manifest.json"
        content = json.loads(manifest.read_text())
        for part in ("implementation", "inputs"):
            content[part] = {Path(k).name: v for k, v in content[part].items()}
        manifest.write_text(json.dumps(content, sort_keys=True, indent=2) + "\n")
        if dest.exists():
            for name in (p.name for p in stage.iterdir()):
                if (stage / name).read_bytes() != (dest / name).read_bytes():
                    raise ValueError(f"Score integrity failure: {name}")
        else:
            stage.rename(dest)
        return read((stage if stage.exists() else dest) / "scores.csv")


ANCHORS = MODEL.parents[1] / "docs/rarity-anchor-l1-ro.txt"


def digest(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def prepare(root):
    rows = read(root / "inventory.csv")
    batch = [r for r in rows if r["status"] == "pending"]
    scores = score(root)
    if not batch:
        if scores:
            raise ValueError("Unexpected scores")
        return (
            dict(
                passed=False,
                remaining=0,
                unknown=sum(r["status"] == "unknown" for r in rows),
            ),
            rows,
            {},
        )
    fields = FIELDS[:3]
    if [[r[k] for k in fields] for r in scores] != [
        [r[k] for k in fields] for r in batch
    ]:
        raise ValueError("Expected exactly the pending IDs and identities")
    targets = {r["word_id"]: r["rarity_level"] for r in scores}
    active = [r for r in rows if r["status"] != "inactive"]
    report = dict(
        remaining=len(batch), unknown=sum(r["status"] == "unknown" for r in active)
    )
    with TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp) / "audit"
        stage.mkdir()
        for name, subset in [("batch", batch), ("active", active)]:
            reference = stage / f"{name}-before.csv"
            candidate = stage / f"{name}-after.csv"
            columns = fields + ["rarity_level"]
            write(reference, columns, subset)
            write(
                candidate,
                columns,
                [
                    {**r, "rarity_level": targets.get(r["word_id"], r["rarity_level"])}
                    for r in subset
                ],
            )
            report[name] = asdict(
                run_quality_audit(
                    candidate_csv=candidate,
                    reference_csv=reference,
                    anchor_l1_file=ANCHORS,
                    min_l1_jaccard=0.7,
                    min_anchor_l1_precision=0.8,
                    min_anchor_l1_recall=0.8,
                    repo=RunCsvRepository(),
                )
            )
        report["passed"] = report["active"]["passed"] and report["batch"]["passed"]
        report["package"] = digest(
            ["loc6-partial-v1", rows, scores, ANCHORS.read_text(), report]
        )
        (stage / "report.json").write_text(json.dumps(report, indent=2) + "\n")
        dest = root / "audit"
        if dest.exists():
            for path in stage.iterdir():
                if path.read_bytes() != (dest / path.name).read_bytes():
                    raise ValueError("Audit integrity failure")
        else:
            stage.rename(dest)
    return report, rows, targets


def validate(root):
    return prepare(root)[0]


def execute(dsn, root, action, approval=None):
    report, rows, targets = prepare(root)
    with psycopg.connect(dsn) as conn:
        conn.execute("SET LOCAL row_security=off")
        conn.execute("SET LOCAL lock_timeout='5s'")
        if action == "dry-run":
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        else:
            conn.execute(
                """LOCK TABLE public.words,loc_private.loc6_added_ids,
            classificator_private.loc6_history,classificator_private.loc6_receipts,
            classificator_private.words_revision_contract IN SHARE ROW EXCLUSIVE MODE"""
            )
        live = snapshot(conn)
        if action == "dry-run":
            if live != rows:
                raise ValueError("Stale LOC6 snapshot")
            return report
        if not report["passed"]:
            raise ValueError("LOC6 quality gates failed")
        if approval != report["package"] or action not in ("apply", "rollback"):
            raise ValueError("Exact package approval required")
        receipt = conn.execute(
            "SELECT applied_hash,rollback_hash FROM classificator_private.loc6_receipts WHERE package=%s",
            (approval,),
        ).fetchone()
        if action == "rollback":
            if not receipt or digest(live) != (receipt[1] or receipt[0]):
                raise ValueError("Missing or stale LOC6 receipt")
            if not receipt[1]:
                inverse = {
                    r["word_id"]: r["rarity_level"]
                    for r in rows
                    if r["word_id"] in targets
                }
                after = transition(conn, live, inverse, action, approval)
                conn.execute(
                    "UPDATE classificator_private.loc6_receipts SET rollback_hash=%s WHERE package=%s",
                    (digest(after), approval),
                )
                verify_receipt(conn, approval, (receipt[0], digest(after)), after)
            return "rolled_back"
        if receipt:
            if digest(live) != receipt[0] or receipt[1]:
                raise ValueError("Stale LOC6 receipt")
            return "applied"
        if live != rows:
            raise ValueError("Stale LOC6 snapshot")
        after = transition(conn, live, targets, action, approval)
        conn.execute(
            "INSERT INTO classificator_private.loc6_receipts(package,applied_hash) VALUES(%s,%s)",
            (approval, digest(after)),
        )
        verify_receipt(conn, approval, (digest(after), None), after)
        return "applied"


def verify_receipt(conn, package, expected, after):
    conn.execute("SET CONSTRAINTS ALL IMMEDIATE")
    saved = conn.execute(
        "SELECT applied_hash,rollback_hash FROM classificator_private.loc6_receipts WHERE package=%s",
        (package,),
    ).fetchone()
    if saved != expected or snapshot(conn) != after:
        raise ValueError("Invalid receipt or side effects")


def transition(conn, live, targets, action, package):
    from .automatic_promotion_postgres import update_levels

    changes = []
    for row in live:
        key = row["word_id"]
        if key in targets and row["rarity_level"] != targets[key]:
            changes.append(
                dict(
                    live_word_id=key,
                    word=row["word"],
                    type=row["type"],
                    expected_level=row["rarity_level"],
                    expected_version=row["revision"],
                    target_level=targets[key],
                )
            )
    if changes:
        update_levels(conn, changes)
    conn.execute(
        """
        INSERT INTO classificator_private.loc6_history(word_id,epoch,revision,level,action,package)
        SELECT w.id,c.epoch,w.classificator_revision,w.rarity_level,%s,%s
        FROM public.words w JOIN loc_private.loc6_added_ids a USING(id)
        CROSS JOIN classificator_private.words_revision_contract c
        WHERE w.id=ANY(%s::bigint[])""",
        (action, package, list(map(int, targets))),
    )
    after = snapshot(conn)
    for old, new in zip(live, after, strict=True):
        expected = old.copy()
        key = old["word_id"]
        if key in targets:
            expected.update(
                status="classified" if action == "apply" else "pending",
                rarity_level=targets[key],
            )
            if old["rarity_level"] != targets[key]:
                if old["revision"] == new["revision"]:
                    raise ValueError("Missing revision")
                expected["revision"] = new["revision"]
        if new != expected:
            raise ValueError("Unexpected LOC6 post-state")
    return after


def main():
    import argparse
    import os

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=["export", "score", "validate", "dry-run", "apply", "rollback"],
    )
    parser.add_argument("directory", type=Path)
    parser.add_argument("--approve")
    args = parser.parse_args()
    action, root = args.action, args.directory
    if action == "score":
        print(json.dumps({"scored": len(score(root))}))
        return
    if action == "validate":
        result = validate(root)
    else:
        dsn = os.environ.get("LOC6_DSN", "").strip()
        if not dsn:
            parser.error("Explicit LOC6_DSN required")
        if action == "export":
            export(dsn, root)
            return
        result = execute(dsn, root, action, args.approve)
    print(json.dumps(result, indent=2))
    if isinstance(result, dict) and not result["passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
