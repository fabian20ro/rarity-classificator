# Nemotron guarded batch · 2026-12-22

**Decision: retain the 55 flagged forms at their archived level 4. Policy accepted. Applied and [independently verified](production-verified.json) on December 22.**

The private candidate uses the 2/5/5 policy with a level-2 floor and the
guard3 conflict rule. This comparison starts from that frozen CSV. It
does not replay the upstream model campaign. Of 83 reviewed forms, 45
carry contextual or semantic risk, five need grammatical review and five
need lexical review. Hold all 58 IDs for those 55 exact forms. None
overlap the 200 protected evaluations. Selection therefore cannot improve
or worsen measured 150/50 results. The effect on population error is unknown.

| Archived level 4 to | Before hold, IDs | After hold, IDs | After hold, forms |
|---|---:|---:|---:|
| 2 | 1,748 | 1,690 | 1,594 |
| 3 | 607 | 607 | 577 |
| 5 | 1,599 | 1,599 | 1,549 |
| Total | 3,954 | 3,896 | 3,720 |

## Acceptance and preflight

- Only these three transitions are in scope. All IDs, exact spellings,
  POS, expected levels and revisions must match. Protect 233 human IDs
  across every POS. Enforce unchanged L1 membership, not just its size.
- [Quality audit](report.json) against the November 7 post-apply snapshot
  gives L1 Jaccard 1.0. Both snapshot and candidate contain 72 of 128
  positive anchors among 876 L1 forms. Precision 8.22% and recall 56.25%
  fail the existing 80% thresholds. The positive list is incomplete.
  These gates do not measure accuracy of L2–L5 changes.
- The previous automatic acceptance binds a specific manifest and
  candidate, and replays wordfreq and fallback only. It cannot authorize
  this candidate. This audit format is deliberately outside that executor.
  Do not reuse the previous approval or pass these CSVs to an uploader.
- [Live read-only preflight](assessment.json) passed after reactivation
  on December 22 at 14:56:01 UTC. All 25 checks passed. The dedicated
  TLS session ended with ROLLBACK. The 77,698 rows matched November 7
  byte for byte, including revisions. The simulated inverse restored every
  live score. No database changes or model calls.
- [Approved policy](POLICY.md) and [approval record](approval.json)
  cover only this frozen batch. The historical assessment and report
  predate approval. They remain unchanged for reproducibility.

## Isolated rehearsal · December 22

The [executor](../../../src/classificator/nemotron_executor.py) defaults to
offline preview. It checks the approved manifest, candidate, inverse,
guards, snapshot, anchor file and approval hashes. Explicit actions share
the existing transaction, compare-and-set update and receipt protocol.
Both directions require the exact expected quality report under lock.
The ledger binds the approval digest, fixture epoch and post-write revisions.

PostgreSQL 17.9 / OrioleDB 1.8 on loopback. Seeded all archived IDs, words,
POS, scores and versions. The harness has a fresh epoch, minimal schema
and test owner. It does not reproduce production grants, RLS or extra
columns. The executor rejects the production epoch and non-fixture DSNs.

- Verified 3,896 changes against all 77,698 candidate rows. Committed
  rollback restored all scores. Updated rows acquired fresh revisions
  twice. All 73,802 untouched rows retained their revisions.
- Missing receipt, stale revision and reapplication after rollback rejected.
  Duplicate requests returned historical receipts. Forced ledger failure
  left both the inventory and receipt table unchanged.

## Production adapter rehearsal

[run_production](../../../src/classificator/nemotron_production.py) defaults to
offline preview. It verifies the local service and CA digests and permissions,
installation capture, previous receipt, epoch, snapshot and accepted package.
No public DSN override. Apply and rollback each require separate authorization
bound to this package plus explicit package confirmation. Both are disabled.
Policy acceptance and merge grant neither operation.

Under the shared inventory and ledger locks, the adapter checks verified TLS,
session identity, role capabilities, memberships, effective grants, column
ACLs, grant options, RLS, triggers, owners, engine, revision contract and
the prior ledger. The adapter repeats these checks before commit. The full
read includes fingerprints of all non-score, non-revision columns. The
executor compares the projected and actual state after the last ledger write.
Historical retries return the receipt without claiming fresh score verification.

The additional integration test used a loopback TLS certificate and the
restricted executor login on PostgreSQL 17.9 / OrioleDB 1.8. The test
substitutes local authorization, service, epoch, schema observations,
fingerprints and a synthetic prior receipt. All 77,698 archived identities,
scores and revisions and the entire frozen batch are real local inputs.
The fixture has one extra data column and RLS enabled. It cannot certify
the hosted pooler, actual grants, schema or external DDL activity.

- Verified 1,690 changes to 2, 607 to 3 and 1,599 to 5. All started at 4.
  Retry found the committed receipt. Rollback restored all scores and
  preserved all 73,802 unaffected revisions.
- Refused TLS downgrade, role, epoch, table/column grants, grant option,
  RLS, policy, trigger, prior receipt and extra-column drift. RLS drift
  also blocked rollback. A late prior-receipt mutation during ledger insert
  aborted both score and ledger writes.
- [Extended read-only preflight](extended-preflight.json) passed after PR #140.
  The owner subsequently authorized one apply. Both operations are disabled again.
  Administrative changes must remain quiescent during execution. Table
  locks do not serialize every role or grant change.

Run with OpenSSL, the private archive and Docker with the pinned image in tests/postgres_harness.py already
available. Use a fresh private directory for artifacts.

```sh
out=$(mktemp -d)
NEMOTRON_ARCHIVE="$archive" HUMAN_PG_ENGINE=orioledb HUMAN_PG_REPORT_PATH="$out/server.json" \
  python -m pytest -q tests/integration/test_nemotron_postgres.py --basetemp="$out/tests"
```

## Private replay

Use the repository Python environment and local build/d1 archive. Choose
a fresh output directory. Review data, secrets and DB snapshots stay private.

```sh
export PYTHONPATH=src
dir=docs/research/2026-12-22-nemotron-guarded-batch
out=$(mktemp -d)/batch
python "$dir/prepare.py" "$archive" "$out"
python "$dir/verify.py" "$out" "$archive/automatic-production-apply-2026-11-07/after/snapshot.csv" 7559c3a3382f1b9fbd1a01fe1c7636c5f06bffc55857760bff5128c3b2a127f1
diff -u "$dir/report.json" "$out/report.json"
```

The manifest pins all inputs and outputs. inventory.csv contains the
retained and proposed levels. held.csv preserves the rejected proposals.
apply.csv includes pre-write revisions. rollback.csv is an inverse plan.
The offline simulation checks every score round trip without manufacturing
post-write revisions. Actual rollback would require the original committed
receipt, matching post-write revisions, identities and levels, with a
transactional abort on any mismatch. No such receipt exists for this batch.
