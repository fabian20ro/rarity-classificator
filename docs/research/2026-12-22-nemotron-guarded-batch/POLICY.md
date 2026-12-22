# Proposed Nemotron L2–L5 acceptance · v1

**Pending explicit acceptance. Audit only.** Neither a successful audit nor a
merged PR authorizes a write. No approval file, executor or database change
is part of this proposal.

## Decision boundary

Accept the provisional risk of this one batch only if all conditions below
are met. Accuracy on the unlabelled population remains unknown. Evidence
of sense compatibility alone cannot establish familiarity. A human score
always wins. An unresolved semantic review keeps its previous score.

1. Bind to the [frozen manifest](README.md#private-replay) with SHA-256
   `7559c3a3382f1b9fbd1a01fe1c7636c5f06bffc55857760bff5128c3b2a127f1`.
   Candidate SHA-256 is
   `03989937db635c5e6095240b24b71f1d50c7e7a6963076d33c125ecf1614f702`.
   Reproduce the package from pinned inputs. A new hash requires a new
   review. Previous wordfreq/fallback acceptance cannot be reused.
2. Allow only 4→2 (1,690 IDs), 4→3 (607) and 4→5 (1,599). Preserve 233
   human IDs and 58 review IDs across all POS. No changes to the other
   rows. The largest proposed move is two levels. Verify the inverse in
   memory against all 77,698 live rows, including expected old versions.
3. Require identical L1 IDs and exact forms. Retain the legacy Jaccard,
   anchor precision and recall checks. The proposal treats the existing
   two anchor failures as diagnostic **only for this unchanged L1 set**
   and only with separate explicit owner acceptance. Require Jaccard 1,
   978 L1 IDs, 876 L1 forms, unchanged 72/876 precision and 72/128 recall
   with the pinned seed. No relaxed global thresholds. Until acceptance,
   the failed gates remain blockers.
4. Require a dedicated TLS-verified read-only preflight, exact snapshot
   including revisions and hashes of other columns, original revision epoch,
   expected receipt and count, stable trigger and RLS definitions, bounded
   grants and unchanged role restrictions. Reject any drift, missing
   evidence or source mismatch. A saved assessment describes only the
   instant of the read. No standing live authorization.
5. Before any future write, require a separately reviewed executor,
   isolated failure and rollback rehearsal, explicit acceptance bound to
   the policy, manifest, candidate and epoch, and a distinct instruction to
   apply. Repeat live checks under transaction locks. Abort on partial
   coverage, concurrent revision changes or mismatched final state. Bind
   rollback to the committed receipt and post-write revisions. Never
   replay the inverse CSV directly.

## Audit replay

Use the repository Python environment and retained private archive. Use a
fresh private folder each time. The first command only reads from the
dedicated database connection and ends with ROLLBACK. The second runs
offline against the pinned batch and snapshot. Keep live.csv and
preflight.json private. An assessment reporting scope and preflight
matches still sets upload_authorized to false.

```sh
export PYTHONPATH=src
dir=docs/research/2026-12-22-nemotron-guarded-batch
batch="$archive/nemotron-batch-2026-12-22"
check=$(mktemp -d)/observations
python "$dir/preflight.py" "$archive" "$check"
python "$dir/acceptance.py" "$batch/package" "$check"
```
