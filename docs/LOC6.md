# LOC 6.0 incremental classification

## Decision and rehearsal · 2026-12-26

**Hold upload.** Isolated PostgreSQL 16.2, propozitii-nostime at 2204d72,
verified import SQL and post-Muse scores. The rehearsal reconstructed the
starting IDs, spelling, POS and levels from the private snapshot plus the old
bootstrap fixture. It installed fresh local revisions and checked every old
row including those tokens after activation. It cannot certify live migration
status, OrioleDB, privileges or the current production epoch.

| Population (IDs) | 1 | 2 | 3 | 4 | 5 | Total |
|---|---:|---:|---:|---:|---:|---:|
| Existing active, preserved |974|7954|5868|61045|1629|77470|
| Existing active rescored for comparison only |968|6256|4341|65905|0|77470|
| Added, proposed |71|501|369|8700|0|9641|
| Active before |974|7954|5868|70686|1629|87111|
| Active proposed |1045|8455|6237|69745|1629|87111|

87,339 persistent IDs including 228 inactive. Zero changed old rows. 82,598
active spellings. 9,597 spellings among additions, 1,929 added IDs sharing
a spelling with an existing active entry. Each ID gets its own evidence row.
The frequency signal is spelling-wide and cannot distinguish homonyms. No
score lookup by spelling, no inherited human decisions and no quotas.

The frozen exact Romanian wordfreq model plus its fitted missing-group median
is the reproducible full-coverage baseline. Historical human, Nemotron and
Muse decisions stay on their IDs. Those campaigns were approved for specific
snapshots and lack equivalent evidence for these additions. Of 9,641 new IDs,
941 have observed frequencies and 8,700 use fallback 4 (90.24% versus 85.07%
on existing active IDs under identical scoring). The 5.17 percentage point
difference describes these complete inventories. Shared spellings preclude
treating IDs as independent samples. No level 5 was produced in either replay.
Absence from wordfreq cannot establish obscurity or accuracy.

| Scope | L1 Jaccard by ID | Anchor precision by form | Anchor recall | Result |
|---|---:|---:|---:|---|
| Added |0/71|2/70|2/128|FAIL|
| Active |974/1045|72/905|72/128|FAIL|
| Minimum |70%|80%|80%|all required|

The migration default gives the batch an empty L1 reference. With this
reference even an empty candidate has Jaccard zero under the existing audit.
The seed list is incomplete and overlaps only two proposed new L1 spellings.
**This migration cannot pass as scored.** Establish an independent ID-level
reference and representative anchor coverage for the new vocabulary before
promotion. Review ambiguous high-frequency forms first and gather extra corpus
evidence for the fallback group. Never turn proposals into their own reference.
No bypass via approval, old receipts, Step4 or an all-4 completion marker.

## Consumer impact

The two scenarios hold LOC6 membership fixed. Generation includes 84,133 IDs.
Levels 1–2 grow from 8,702 to 9,225 eligible rows. Rebus uses the adjacent
project's export_consumers.py with normalized conflicts excluded. 76,677
usable keys and 4,316 conflict groups in both cases. Levels 1–2 grow from
7,138 to 7,392 keys. These are supply counts. No sentence or puzzle quality
claims. The legacy Rebus downloader still reads words and includes retirees.

## Reproduce locally

Run from a trusted source checkout with Python 3.11+, PostgreSQL 15+ tools
and the adjacent private fixtures. Keep every generated artifact private.
The rehearsal creates a new Unix-socket cluster, verifies import-loc.sql,
reconstructs the starting fixture, runs V6/V7 and activation, checks preservation,
scores, projects consumer impact and stops after read-only verification.
Exit 2 is expected on the recorded fixture. Server errors exit separately.

```bash
python -m pip install -e '.[dev,evaluation,frequency]'
export LOC6_PGBIN="$(pg_config --bindir)"
python scripts/check.py
bash scripts/rehearse-loc6.sh "$HOME/git/propozitii-nostime" \
  "$HOME/git/word-rarity-classifier/build/d1/muse1396/production-2026-12-26/snapshot.csv" \
  "$PWD/build/loc6-rehearsal"
cat build/loc6-rehearsal/impact.json
```

The real migration fixture only exercises refusal. tests/test_loc6.py also
exercises commit, lost receipt, retries, concurrent revision changes and inverse
on a tiny synthetic passing cohort with a one-word anchor file and an existing
level 1 at insertion. All thresholds are identical. Never use that fixture as
an operational reference.

## Deployment sequence (separate authorization required)

1. Stop writers, archive prior campaigns, take a coordinated backup and verify
   the target's actual schema. Require the existing sequence-v1 revision
   installation. Check RLS visibility, trigger compatibility, table access
   method, role grants and backup recovery on a matching staging server.
   Rehearse the statement transition table on OrioleDB before deployment.
   No changes to grants or production were performed by this rehearsal.
2. propozitii-nostime owns morphology. Follow docs/loc.md through V6 and V7.
   **Before import-loc.sql**, a trusted owner installs the one-time prerequisite
   below. The activation role needs private schema usage, history insert and
   revision/cohort reads. Do not grant the ledger to application/API roles.
   The insert trigger records only word IDs created by the same V7 statement
   as the cohort. Existing cohort rows never get synthetic insert receipts.
   If activation already happened, preserve the current history, export the
   unknowns and reconcile against a trusted activation backup before proceeding.
3. Run the verified adjacent import. Check that all new IDs have insert events.
   public.loc_words drives Step1, current levels and CSV-based experiments,
   stats, review and campaigns. public.words remains the full integrity and
   write boundary. Historical human/automatic/Nemotron adapters and installation
   checks keep full-table fingerprints and trigger checks. Never reuse their
   approvals. Expire old worker credentials and binaries before reopening.
   The adjacent classify.csv is a raw cohort export and includes completed IDs.
4. Use a fresh directory per inventory state. Set LOC6_DSN via a protected
   environment. Require complete read visibility on both views' dependencies,
   words, revisions and private ledgers. Apply needs transaction locks, UPDATE
   on words, history insert and receipt insert/update. Keep DDL and history
   mutation restricted to trusted administrators. Generic Step4 writes disabled.

```bash
# Owner only, once between V7 and activation
psql -X -v ON_ERROR_STOP=1 "$LOC6_DSN" -f docs/sql/2026-12-26-loc6.sql

# After activation
run=build/loc6-campaign
python -m classificator.loc6 export "$run"
python -m classificator.loc6 score "$run"
python -m classificator.loc6 validate "$run"
python -m classificator.loc6 dry-run "$run"
```

inventory.csv retains inactive, existing, pending, classified and unknown IDs.
active.csv and pending.csv are Step2-compatible. Unknown revisions are
quarantined. Re-run the same commands after interruption. Published outputs
must match deterministic replay. Unpublished offline stages restart from
their input CSV. No LLM is called. Retain the whole directory and exact code,
dependencies, anchors and model for rollback. Inspect scored/scores.csv,
audit/report.json, audit/batch-before.csv (inverse), audit/batch-after.csv
and both active CSVs. A failed gate or empty batch exits 2. Stop there.

5. Only after both audits pass, get explicit approval for the exact package
   digest from the report. Provide that independently reviewed value in
   APPROVED_SHA256. Never automate approval from the generated report.

```bash
python -m classificator.loc6 apply "$run" --approve "${APPROVED_SHA256:?}"
# Only for separately authorized recovery
python -m classificator.loc6 rollback "$run" --approve "${APPROVED_SHA256:?}"
```

Apply checks the complete live snapshot after locking, compares ID, revision,
spelling, POS and prior level on changed rows, records every pending decision
including unchanged 4s and verifies the entire post-state and receipt.
Retries require that exact post-state. Rollback restores levels with fresh
revision tokens and returns the batch to pending. Any unrelated drift stops
automatic recovery. Preserve evidence and reconcile separately. Re-export
to a fresh directory after commit or rollback.

6. Refresh generation counts and export the crossword supply again from
   propozitii-nostime. Pass the absolute words.json via generator-rebus
   `--words` and retain conflicts.json. Repeat after any authorized rollback.

```bash
cd "$HOME/git/propozitii-nostime"
mkdir -p build/loc6-export
psql -X -q -v ON_ERROR_STOP=1 "$LOC6_DSN" -f scripts/loc/export.sql > build/loc6-export/source.csv &&
  python3 -B scripts/loc/export_consumers.py build/loc6-export/source.csv
```

## Nemotron Decision experiment

[Private staging and independent 4/5 protocol](research/2026-12-26-loc6-nemotron/README.md). No promotion path.
