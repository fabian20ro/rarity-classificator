# Nemotron guarded batch · 2026-12-22

**Decision: retain the 55 flagged forms at their archived level 4. Block application.**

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
- Live preflight attempted December 22. The dedicated connection failed
  before authentication. Supabase reported the project inactive and the
  read-only query was unavailable. No live state or privileges verified.
  No restoration, database writes or model calls.
- Before any future decision, require a successful dedicated read-only
  preflight checking the revision epoch, role privileges, RLS, triggers,
  ledger, full snapshot and guard rows. Reject drift and regenerate from
  verified inputs. A separate policy, executor support with transactional
  checks, isolated rehearsal and explicit acceptance are still required.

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
