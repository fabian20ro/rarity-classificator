# Iteration Log

> Append-only journal of AI agent work sessions on this project.
> **Add an entry at the end of every iteration.**
> When patterns emerge (same issue 2+ times), promote to `LESSONS_LEARNED.md`.

## Format

Each entry should follow this structure:

---

### [YYYY-MM-DD] Brief Description of Work Done

**Context:** What was the goal / what triggered this work
**What happened:** Key actions taken, decisions made
**Outcome:** Result — success, partial, or failure
**Insight:** (optional) What would you tell the next agent about this?
**Promoted to Lessons Learned:** Yes/No

### [2026-05-13] Synced README quickstart with Step5 local-id contract

**Context:** The README quickstart showed the Step5 rebalance command but did not restate the strict batch-local `local_id` contract beside the runnable example.
**What happened:** Added a short Step5 reminder under the README quickstart so the example now says selections are exact-count, unique `local_id` values in `1..N`, with no `0` and no word-id fallback. Also recorded the same doc-surface lesson in `LESSONS_LEARNED.md` and appended this iteration note.
**Outcome:** Success. The quickstart now matches the parser/request contract more closely, and the repo-local learning log was updated as required.
**Insight:** Command snippets that drive a strict parser should restate the boundary right where the user copies them.
**Promoted to Lessons Learned:** Yes

---

### [2026-02-20] Restored rarity after reset by remapping shifted word IDs

**Context:** Requested immediate upload of the latest computed rarity file after DB rarity was reset to level 4 for all rows.
**What happened:** Ran `step4-upload` on the latest CSV and got `updated=0` with all rows `missing_db_word`; verified DB `words.id` range shifted (`155397..233094`) versus candidate IDs (`77699..155396`); validated deterministic remap `new_id = old_id + 77698` against DB samples; generated remapped CSV `rb_l4split25k_20260215_134927.idshift77698.csv`; reran `step4-upload --mode partial` successfully.
**Outcome:** Success. Upload updated `77,698` rows and DB rarity distribution is now `1:1234, 2:6610, 3:12517, 4:25000, 5:32337` (not all 4 anymore).
**Insight:** After table recreation/reset, ID domains may shift even when `(word,type)` content is unchanged; step4 partial uploads can silently become no-op with `missing_db_word` unless IDs are remapped.
**Promoted to Lessons Learned:** Yes

---

### [2026-02-20] Added rarity-only upload regression test and blocked restore upload on gate failure

**Context:** Requested restoration of `words.rarity_level` after DB was reset to 4 for all rows, using the latest computed CSV while ensuring schema additions are not overwritten.
**What happened:** Added `tests/test_word_store.py` to assert `update_rarity_levels_chunked` executes only `UPDATE words SET rarity_level = %s WHERE id = %s` with `(level, word_id)` payloads and no-op behavior for empty updates; ran full unit suite; validated candidate CSV integrity/distribution; ran mandatory `quality-audit` against `build/rarity/reference/current_db_levels.csv`.
**Outcome:** Partial success. Code safety test and unit suite passed, but quality gate failed (`l1_jaccard=0.0267`, `anchor_l1_precision=0.0479`, `anchor_l1_recall=0.4219`), so upload was not executed per policy.
**Insight:** Recovery uploads can be intentionally blocked by strict reference-based gates when candidate and reference represent different states; gate policy/reference selection must match the restore objective.
**Promoted to Lessons Learned:** Yes

---

### [2026-02-15] Uploaded final rebalance output to Supabase

**Context:** Rebalance run finished with target distribution (`L4=25k`, rest of previous L4 moved to L5).
**What happened:** Ran `step4-upload` in partial mode for `rb_l4split25k_20260215_134927.csv` and validated DB distribution with direct SQL counts.
**Outcome:** Success. DB now reflects `1:1234, 2:6610, 3:12517, 4:25000, 5:32337`.
**Insight:** N/A
**Promoted to Lessons Learned:** No

---

### [2026-02-15] Mirrored Step5 batch progress into main run log

**Context:** Requested batch progress visibility in the main log stream used for tailing.
**What happened:** Updated Step5 to append each batch progress payload to both `rebalance/progress/<run>.progress.jsonl` and `rebalance/runs/<run>.jsonl` (`event=batch_progress`), added tests, and ran full unit suite.
**Outcome:** Success. New/resumed Step5 processes now expose per-batch progress directly in the primary run log.
**Insight:** Logging progress in the same stream operators already tail reduces observability friction during long retries.
**Promoted to Lessons Learned:** No

---

### [2026-02-15] Added Step5 structured progress logs with picked words

**Context:** Needed Step5 logs to show explicit progress and exactly which words were picked per batch.
**What happened:** Added `rebalance/progress/<run>.progress.jsonl` output with per-batch counters and picked word ids/words, kept checkpoint compatibility for resume, added tests, and updated runbook docs.
**Outcome:** Success. New Step5 runs (or resumed runs after restart) produce progress logs suitable for live tailing and audit.
**Insight:** Checkpoint-compatible logging allows richer observability without sacrificing resumability.
**Promoted to Lessons Learned:** Yes

---

### [2026-02-15] Started level-4 to level-5 rebalance run in tmux

**Context:** Requested rebalance to keep about 25k words on level 4 and move the remainder of current level-4 words to level 5.
**What happened:** Started Step5 run `rb_l4split25k_20260215_134927` in detached tmux with transition `4:4` and `--lower-ratio 0.45589657` from input `initial_20260215_034523.csv`.
**Outcome:** In progress. Process is running in tmux and writing Step5 run logs under `build/rarity/rebalance/runs/`.
**Insight:** For this objective, transition `4:4` is the correct split mode; it controls the kept count in level 4 while moving the rest to level 5.
**Promoted to Lessons Learned:** No

---

### [2026-02-15] Uploaded new run and added low-confidence review app with L1 gate

**Context:** Requested production upload of the latest run and a way to continuously validate Level 1 quality with human review.
**What happened:** Uploaded `build/rarity/runs/initial_20260215_034523.csv` via `step4-upload` (partial), implemented `review-low-confidence`/`review` interactive labeling app, implemented `l1-review-check` threshold gate, and integrated docs/tests.
**Outcome:** Success. New rarity levels are uploaded, and an operator workflow now exists to review lowest-confidence words and enforce L1 precision thresholds.
**Insight:** Combining anchor checks with recurring low-confidence human review gives stronger L1 protection than either alone.
**Promoted to Lessons Learned:** Yes

---

### [2026-02-15] Compared latest Step2 run with current DB rarity levels

**Context:** Needed Jaccard and distribution comparison between latest generated run and currently stored DB levels.
**What happened:** Exported current DB levels to `build/rarity/reference/current_db_levels.csv`, ran `rarity-distribution` on candidate/reference, then ran `quality-audit` with `--reference-csv`.
**Outcome:** Success. Produced L1 Jaccard and side-by-side distribution snapshots for direct comparison.
**Insight:** N/A
**Promoted to Lessons Learned:** No

---

### [2026-02-15] Added rarity-distribution CLI utility and docs integration

**Context:** Needed a quick way to inspect rarity level distribution directly from generated CSV outputs.
**What happened:** Implemented `classificator rarity-distribution` (alias `dist`), added parser/tests, updated README/RUNBOOK/AGENTS docs, and executed it on the latest Step2 output.
**Outcome:** Success. Distribution can now be checked with a single command and is integrated into operational docs.
**Insight:** Fast distribution visibility helps catch obvious skew earlier in the pipeline.
**Promoted to Lessons Learned:** Yes

---

### [2026-02-15] Consolidated lessons into single root file

**Context:** Requested to merge duplicate lessons files into the root project lessons file.
**What happened:** Merged remaining unique wording from `docs/LESSONS_LEARNED.md` into root `LESSONS_LEARNED.md`, updated README reference, removed the duplicate docs file, and ran unit tests plus a `quality-audit` smoke command.
**Outcome:** Success. Lessons are now maintained in one authoritative location at project root, and verification commands passed.
**Insight:** Keeping a single lessons source prevents divergence in future agent sessions.
**Promoted to Lessons Learned:** Yes

---

### [2026-02-14] Synced docs and memory with external system contract

**Context:** Imported the updated external classifier description from the `propozitii-nostime` reference document.
**What happened:** Updated boundary/contract docs (`README`, onboarding, handover, pipeline design), recorded validated operational lessons in both lessons files, ran unit tests, and executed a `quality-audit` smoke command.
**Outcome:** Success. Repository docs now reflect current ownership boundary, strict Step5 rules, mandatory semantic quality gates, and partial-upload default; verification commands passed.
**Insight:** Cross-repo boundary wording should be kept explicit to prevent runtime/code ownership confusion.
**Promoted to Lessons Learned:** Yes

---

### [2026-05-10] Hardened selected-word-id parsing to reject non-local fallbacks

**Context:** `selected-word-id` mode is supposed to obey the strict batch-local id contract (`1..N`, no zero, no word-id fallback).
**What happened:** Removed the word/positional fallback path from `LmStudioResponseParser._coerce_selections_to_word_ids`, added a regression test that `[0]` is rejected, and verified the full unit suite with `PYTHONPATH=src python3 -m unittest discover -s tests -p 'test_*.py'`.
**Outcome:** Success. The parser now fails fast when the model returns non-local ids instead of silently reinterpreting them.
**Insight:** For batch-local selection flows, permissive recovery creates contract drift; it is better to reject bad ids than guess.
**Promoted to Lessons Learned:** Yes

---

### [2026-05-11] Rejected duplicate local IDs in selected-word-id parsing

**Context:** Strict Step5 selection contracts require exact-count local ids with no duplicates, but the parser only deduped repeated ids and could still accept `[1, 1]` when one id was expected.
**What happened:** Updated `LmStudioResponseParser._coerce_selections_to_word_ids` to track seen local ids and raise on duplicates, added a regression test, and reran the full unit suite.
**Outcome:** Success. Duplicate local ids now fail fast instead of slipping through exact-count validation.
**Insight:** Unique-count checks are not enough for batch-local selection contracts; duplicate detection must be explicit.
**Promoted to Lessons Learned:** Yes

---

### [2026-05-11] Added mixed-shape duplicate-id coverage for selected-word-id parsing

**Context:** The parser normalizes selected ids from ints, strings, and dicts, so duplicate detection should be exercised across shape boundaries instead of only with repeated scalar ids.
**What happened:** Added a regression test that mixes an int local id and a dict local id with the same value, then reran the focused `tests.test_response_parser` suite.
**Outcome:** Success. The new test passed, and the strict duplicate-id contract is now covered across heterogeneous LM response shapes.
**Insight:** Normalization boundaries are where duplicate bugs hide; mixed-shape fixtures are worth adding whenever a contract accepts more than one input form.
**Promoted to Lessons Learned:** Yes

---

### [2026-05-12] Hardened selected-word-id request schema

**Context:** Step5 selected-word-id mode already had strict parser validation, but the request builder still allowed implicit expected-count fallback when generating JSON Schema.
**What happened:** Added a request-builder guard that requires `expected_items` in selected-word-id schema mode, and added focused tests covering the exact-count/uniqueItems schema plus the missing-count failure path. Ran the request-builder and response-parser tests, then the full unit suite.
**Outcome:** Success. Schema generation now matches the parser's exact-count contract and the full test suite passed.
**Insight:** The request schema is part of the same contract as the parser; if they diverge, the model can be prompted into a shape the runtime will reject.
**Promoted to Lessons Learned:** Yes

### [2026-05-12] Rejected impossible expected count in selected-word-id request schema

**Context:** Selected-word-id request generation already required exact-count JSON Schema, but it still allowed `expected_items` values larger than the batch size.
**What happened:** Added a guard in `LmStudioRequestBuilder.build_request` to fail fast when `expected_items > len(batch)`, added a focused regression test in `tests/test_request_builder.py`, updated `LESSONS_LEARNED.md`, and reran the request-builder, response-parser, step5 progress, and full unit suites with `PYTHONPATH=src`.
**Outcome:** Success. The request builder now refuses impossible exact-count schemas instead of generating prompts the model cannot satisfy.
**Insight:** Exact-count contracts need both shape validation and feasibility validation; a schema can still be invalid for the current batch even when it is structurally correct.
**Promoted to Lessons Learned:** Yes

### [2026-05-12] Synced README quality gate with mandatory anchor recall

**Context:** The README quality gate example still showed only Jaccard and anchor precision, while the CLI and runbook already require anchor recall too.
**What happened:** Updated the README quality gate example to include `--min-anchor-l1-recall 0.70`, so the quickstart matches the actual `quality-audit` contract.
**Outcome:** Success. Documentation now reflects the full gate threshold set used by the tool.
**Insight:** Quality-gate examples need to stay in lockstep with the CLI flag set, or the quickest path becomes the wrong path.
**Promoted to Lessons Learned:** No

### [2026-05-13] Clarified Step5 contract in runbook

**Context:** The operator runbook showed the Step5 command, but the exact-count local-id contract was only stated in higher-level docs.
**What happened:** Added a short Step5 contract reminder to `docs/RUNBOOK.md` so the rebalance section now explicitly says selections must be exact-count `local_id` values in `1..N`, with no duplicates, no `0`, and no word-id fallback.
**Outcome:** Success. Operator-facing docs now restate the strict batch-local contract where the command is shown.
**Insight:** Small contract reminders belong next to the operational command, not only in overview docs.
**Promoted to Lessons Learned:** No

### [2026-05-13] Clarified Step5 contract in onboarding

**Context:** The onboarding checklist still sent readers through the validation flow without restating the strict batch-local Step5 selection contract.
**What happened:** Added a short reminder to `docs/ONBOARDING.md` so the first-safe-validation flow now says Step5 selections must be exact-count `local_id` values in `1..N`, with no duplicates, no `0`, and no word-id fallback.
**Outcome:** Success. The onboarding path now mirrors the same strict Step5 contract already shown in the README and runbook.
**Insight:** First-run checklists should restate the strictest selection contract where new contributors are most likely to see it.
**Promoted to Lessons Learned:** No

---

### [2026-05-14] Hardened selected-word-id request building against impossible counts

**Context:** The Step5 selected-word-id contract already had parser/schema guards, but the request builder still coerced `expected_items=0` to `1` in non-schema mode.
**What happened:** Updated `LmStudioRequestBuilder.build_request` so selected-word-id mode now rejects `expected_items <= 0` and counts larger than the batch before any response-format branching; added focused request-builder tests for the non-schema zero-count and overflow cases.
**Outcome:** Success. The request builder now fails fast on impossible exact-count selection requests in every response-format mode, and the full unit suite passed.
**Insight:** Contract validation belongs at the request boundary, not only in the schema branch.
**Promoted to Lessons Learned:** Yes

---

### [2026-05-14] Synced Step5 contract wording across handover and design docs

**Context:** The strict Step5 local-id contract was already enforced in code and covered in README/runbook/onboarding, but the handover and pipeline design docs still used shorter wording.
**What happened:** Expanded the Step5 wording in `docs/HANDOVER.md` and `docs/PIPELINE_DESIGN.md` to restate the exact batch-local contract: exact-count `local_id` values in `1..N`, unique, no `0`, no word-id fallback.
**Outcome:** Success. The operator-facing design docs now mirror the same contract language as the executable request/parser boundary.
**Insight:** Small contract reminders belong in every operator-facing surface, not just the main quickstart.
**Promoted to Lessons Learned:** No

---

### [2026-05-14] Restated Step5 contract in selection-repair prompt

**Context:** The Step5 recovery prompt still said "select the most common entries" without explicitly repeating the batch-local exact-count contract that the parser and request builder already enforce.
**What happened:** Tightened `SELECTION_REPAIR_SYSTEM_PROMPT` and `SELECTION_REPAIR_USER_TEMPLATE` in `src/classificator/lm/client.py` so repair mode now restates exact-count `local_id` `1..N`, uniqueness, no `0`, and no `word_id` fallback; added a focused unit test for the prompt strings.
**Outcome:** Success. The recovery prompt now mirrors the strict Step5 contract instead of leaving it implicit, and the focused unittest passed.
**Insight:** Repair prompts are part of the same contract surface as the main request builder; if they stay vague, they can reintroduce drift during fallback paths.
**Promoted to Lessons Learned:** Yes

---

### [2026-05-14] Pinned upload-mode parser defaults and aliases

**Context:** The upload-mode and merge-strategy parsers are part of the CLI contract, but they had no direct unit coverage for default handling or accepted aliases.
**What happened:** Added `tests/test_models.py` to pin `UploadMode.parse` defaulting to `partial`, accepting `full-fallback` and `full_fallback`, rejecting unknown values, and to cover the `Step3MergeStrategy.parse` aliases and rejection path. Verified the new test file with `PYTHONPATH=src python3 -m unittest tests.test_models` after discovering `python` is not installed in this environment.
**Outcome:** Success. The parser contract now has direct regression coverage for its documented defaults and aliases.
**Insight:** Small enum parsers are easy to drift; pinning their defaults and accepted spellings keeps CLI behavior stable.
**Promoted to Lessons Learned:** No

---

### [2026-05-14] Clarified Step5 CLI help and fixed broken docstring syntax

**Context:** The Step5 CLI entrypoint help was vague, and importing `classificator.cli` exposed literal escaped docstring quotes that broke Python syntax.
**What happened:** Repaired the escaped docstrings in `src/classificator/cli.py`, expanded the `step5`/`step5-rebalance` help text to restate the batch-local exact-count `local_id` contract, and added a focused CLI-help test.
**Outcome:** Success. The CLI module imports cleanly again, and the help text now points operators at the strict Step5 selection contract.
**Insight:** Syntax verification can catch mechanical text corruption before it turns into a runtime blocker.
**Promoted to Lessons Learned:** Yes

---

### [2026-05-15] Mirrored Step5 help contract into docs and tests

**Context:** The Step5 CLI help and README quickstart already named the strict batch-local selection contract, but the wording could better mirror the parser/request boundary and the help test needed to survive argparse wrapping.
**What happened:** Expanded `src/classificator/cli.py` help text for `step5` and `step5-rebalance` to include `unique`, `no 0`, and `no word-id fallback`; added the same reminder to the README quickstart; strengthened `tests/test_cli_help.py` with stable substrings instead of one wrapped line; recorded the wrapping caveat in `LESSONS_LEARNED.md`.
**Outcome:** Success. Focused CLI-help verification passed with `PYTHONPATH=src python3 -m unittest tests.test_cli_help`.
**Insight:** Generated help text can wrap, so assertions should target durable substrings rather than one exact line.
**Promoted to Lessons Learned:** Yes

---

### [2026-05-15] Tightened selected-word-id parsing for out-of-range ids

**Context:** The selected-word-id parser already enforced exact-count and duplicate checks, but malformed responses could still include extra out-of-range local ids that were silently ignored if enough valid ids remained.
**What happened:** Hardened `src/classificator/lm/response_parser.py` so selected-word-id mode now requires integer `local_id` values on every result item and rejects any `local_id` outside the current batch range. Added a regression test in `tests/test_response_parser.py` for out-of-range ids.
**Outcome:** Success. Focused response-parser tests passed with `PYTHONPATH=src python3 -m unittest tests.test_response_parser -v`.
**Insight:** Exact-count selection contracts need to reject extra malformed ids, not just count the valid ones, or invalid model output can slip through with a superficially correct total.
**Promoted to Lessons Learned:** Yes

---

### [2026-05-15] Clarified handover upload wording

**Context:** The handover doc still said `full-fallback` uploads during experiments unless explicitly intended, which read awkwardly next to the project-wide partial-default contract.
**What happened:** Reworded the `docs/HANDOVER.md` do/don't line to say `Avoid full-fallback uploads unless explicitly intended.` so it matches the rest of the upload-mode guidance more directly.
**Outcome:** Success. Documentation now states the same upload-mode intent more plainly.
**Insight:** Small contract wording fixes are easiest to trust when the negative case is phrased directly.
**Promoted to Lessons Learned:** No

---

### [2026-05-15] Made step4 alias help discoverable in argparse output

**Context:** The `step4` alias was present, but its detailed upload-mode guidance only showed up in the top-level parser help. The alias subcommand's own `format_help()` output stayed generic because `help=` alone does not surface there.
**What happened:** Expanded `src/classificator/cli.py` so `step4` now carries the same partial-default / `full-fallback` wording in both `help=` and `description=`, added a focused CLI-help regression for the alias output, and recorded the argparse behavior in `LESSONS_LEARNED.md`.
**Outcome:** Success. Focused CLI-help verification passed with `PYTHONPATH=src python3 -m unittest tests.test_cli_help`.
**Insight:** For subcommand aliases, put operator-facing wording in `description=` if you want it visible in the alias's own help output.
**Promoted to Lessons Learned:** Yes

---

### [2026-05-16] Added README tip for undecided review labels

**Context:** The README human-review example showed `review-low-confidence`, but the `--include-undecided` queue option was only called out in the runbook.
**What happened:** Added a short shell-comment tip beside the README `review-low-confidence` example so operators can rediscover `--include-undecided` from the top-level quickstart.
**Outcome:** Success. The README now points at the existing undecided-label queue path without changing behavior.
**Insight:** Small queue-affordance notes are most useful when they sit next to the copy/paste command.
**Promoted to Lessons Learned:** No

---

### [2026-05-16] Surfaced undecided-review recovery tip in the runbook

**Context:** The README already showed `--include-undecided` beside the human-review example, but the operator runbook still only mentioned it in the label legend.
**What happened:** Added the same `--include-undecided` tip as a shell comment beside the `review-low-confidence` example in `docs/RUNBOOK.md` so the recovery affordance is visible where operators launch the queue.
**Outcome:** Success. The runbook now mirrors the review-queue recovery path at the point of use.
**Insight:** Queue recovery switches are easier to rediscover when they sit next to the copy/paste command.
**Promoted to Lessons Learned:** Yes

---

### [2026-05-16] Surfaced review recovery flag in CLI help

**Context:** The `review-low-confidence` command already supported `--include-undecided`, but that recovery affordance was only visible in the shell comment tip and not in the subcommand's own help description.
**What happened:** Updated `src/classificator/cli.py` so both `review-low-confidence` and its `review` alias mention `--include-undecided` in `description=` as well as `help=`; added focused CLI-help coverage in `tests/test_cli_help.py`; verified the touched surface with `PYTHONPATH=src python3 -m unittest tests.test_cli_help tests.test_review_low_confidence`.
**Outcome:** Success. The recovery flag now surfaces in both the primary command help and the alias help, and the focused tests passed.
**Insight:** If a recovery flag matters during operator use, expose it in the subcommand description so `format_help()` shows it on every entry point.
**Promoted to Lessons Learned:** Yes

---

### [2026-05-17] Tightened Step5 selected-id contract test

**Context:** Compound Autopilot picked the existing Step5 contract plan, which called for verifying the rebalance path does not drift toward 0-based local-id handling.
**What happened:** Reworked `tests/test_step5_contract.py` from a passive output word-id check into a mocked Step5 run that forces LM selection, asserts `ScoringOutputMode.SELECTED_WORD_IDS`, asserts exact expected item count, verifies progress has one selected id and no `0`, and checks the output level update matches the selected word.
**Outcome:** Success. Focused Step5 contract test and full unit discovery both pass.
**Insight:** No new reusable lesson; this reinforced existing Step5 local-id contract guidance.
**Promoted to Lessons Learned:** No

---

### [2026-05-19] Added PR CI for compound gate

**Context:** `make gate` blocked on this repo because GitHub reported no PR checks for the branch.
**What happened:** Added `.github/workflows/ci.yml` with a pull-request test job that runs the documented unittest command, then verified locally with `PYTHONPATH=src python3 -m unittest discover -s tests -p 'test_*.py'`.
**Outcome:** Success. Local tests pass; the branch now has a workflow for GitHub to report in the PR status rollup.
**Insight:** Compound gate cannot turn green for a repo with an open PR and no GitHub Actions workflow because the PR status rollup stays empty.
**Promoted to Lessons Learned:** Yes

---

### [2026-07-13] Reduced Compound unittest progress noise

**Context:** Compound local-green used unittest verbose mode for the full suite, producing hundreds of per-test lines even when successful.
**What happened:** Changed the central roster command and preferred-check hint from `-v` to `-q`. Project CI remains unchanged and failures still retain unittest tracebacks and summaries.
**Outcome:** Focused runtime-config and quiet/full-suite verification passed.
**Insight:** Runner verbosity belongs in central orchestration when project CI already uses a concise command.
**Promoted to Lessons Learned:** No

---

### [2026-08-04] Migrate repository to Rarity Classificator

**Context:** Git transport for `word-rarity-classifier` was disabled, so the repository was recovered into `rarity-classificator` from a verified full-ref bundle.
**What happened:** Updated the product title, current repository ownership references, and downstream links to the already-migrated `propozitii-absurde` identity. Preserved the Python package and CLI name `classificator` as the stable executable contract.
**Outcome:** Success. Ruff and all 372 unit tests pass from the replacement repository.
**Insight:** A repository rename should update current integration-boundary documentation while preserving stable CLI/package identifiers and historical iteration records.
**Promoted to Lessons Learned:** No

### [2026-09-07] Complete JSON distribution acceptance

**What happened:** Added executable known/empty distribution and CLI JSON acceptance tests, alias coverage, and an exact legacy text-output assertion. Reused the existing distribution accumulator during CSV traversal instead of expanding counts into a second list of individual levels.
**Verification:** New no-re-expansion regression failed before the fix; all 35 focused tests passed after. Container-isolated local-green passed Ruff and all 437 unit tests.
**Insight:** A changed test file is not proof of added coverage; assertions must exercise the promised behavior. JSON serialization needs only five aggregated counts, not another per-row allocation.
**Promoted to Lessons Learned:** No

### [2026-09-13] CSV-safe dry-run preview

**What happened:** Replaced comma joining with standard CSV serialization for the
three-row dry-run preview. No output files written; normal export unchanged.
**Verification:** Regression tests failed for comma/newline fields before the fix;
13 step1 tests pass after. Actual container local-green: Ruff and444 tests PASS.
**Insight:** Preview correctness needs escaping coverage even when happy-path output passes.
**Promoted to Lessons Learned:** Yes

### [2026-09-25] Recover chained quality-audit coverage with valid fixtures

**What happened:** Reproduced the recovered test failure: a generic mocked CSV
repository had no level headers, so the passing case failed before the audit.
Replaced that uncommitted recovery design with isolated temporary CSVs, the real
repository and quality audit. Only the network-backed rebalance step is replaced.
Covered passing output, independent Jaccard rejection and anchor rejection, plus
the final candidate path and threshold forwarding. Production checks unchanged.
**Verification:** Recovered fixture failed as expected. Three replacement tests
pass; an in-memory counterexample that ignores failed audits causes both negative
tests to fail. Container local-green: Ruff and all 451 tests PASS.
Expanded verification with pytest found six pre-existing failures among 499
tests (493 passed): three fuzzy-matcher expectations contradict current behavior,
three JSON-repair tests constrain incidental whitespace. These function-style
tests are not collected by the current unittest-only roster and CI commands.
Runner migration needs a separate requirement/test audit; no unrelated semantics
changed here. This is a verification gap, not a fully green complete test suite.
**Insight:** Gate tests need fixtures satisfying earlier validations; replacing
the gate itself with a canned result cannot prove its threshold behavior.
**Promoted to Lessons Learned:** Yes

## 2026-09-29 — Complete verification and fuzzy identity contract

Maintenance-reserved Word; no concurrent cron edit. Baseline full pytest:
494 passed / 6 failed / 23 subtests. Three matcher assertions used incorrect edit
distances; three JSON repair assertions constrained incidental whitespace.

TDD: new matcher/parser regressions initially 3 failed / 4 passed. Proven defect:
the prefix shortcut accepted distance-four `abcdef`/`abxyzw`, assigning an
unrelated response score to the pending word. Initial import e4fe441 establishes
the original normalized distance <=2 contract; restore it through the existing
distance helper, preserving legitimate typo recovery and strict Step5 unchanged.
Correct mathematical expectations; use parsed JSON values where valid. Replace
repeated shortcut-specific tests with explicit distance cases and parity checks.

One project-owned `python scripts/check.py` now runs Ruff and full pytest, used
by CI and requested for Compound local-green. Project pytest configuration
discovers both unittest classes and function tests; updated stale planner advice.
Removed redundant 8b536b1 mocked audit test: existing real-CSV tests already prove
all eight steps, final candidate path, forwarded thresholds, independent Jaccard
and anchor rejection, and passing output. No production gate weakened.

Verification: Ruff PASS; 536 pytest tests +23 subtests PASS. AST-to-pytest
collection audit: all 27 standalone test definitions included (parametrization
expands these), 536 total items. In-memory audit-bypass mutant killed by both
negative real-CSV tests (2 failed / 1 passed). Check-command tests prove lint
fail-fast and propagation of pytest exit5/no collection. No live DB/model calls.
Host legacy .venv Python points into unavailable Xcode runtime; tests used an
isolated container /tmp venv with already-declared dev dependencies instead.
Architecture decision: docs/adr/001-complete-project-verification.md.


## 2026-10-15 — Repair eight whole-codebase review findings

User requested all eight fixes, regressions, push and PR, conditional on GitHub activity.
Verified repository unarchived; PR #79 merged 2026-10-14 22:12 UTC (2026-10-15
01:12 Europe/Bucharest), with daily merged PRs during the preceding week. Started
from latest origin/main dc98588 on codex/fix-review-regressions; original dirty
checkout preserved.

Red-to-green fixes at existing public boundaries:
- Step1 consumes actual BaseWordRow attributes, including sort/null/dry-run paths;
  real WordStore with only DB connection mocked round-trips escaped CSV data.
- Successful flock no longer raises; contention handled through BlockingIOError;
  real lock tests cover normal release, exceptions, interruption and rejected handles.
- Nontrivial Step5 batches no longer pass unsupported rng to selection helper.
- Selector rejects malformed counts, duplicate/foreign/nonpositive IDs and wrong
  levels before assignments/checkpoints. Removed random auto-fill/truncation.
- Both upload modes require reference/anchors and finite 0..1 thresholds, rerun
  all three semantic gates, and block before DB access on invalid configuration
  or independent Jaccard/precision/recall failure. CLI defaults now match API.
- Audit follows final_level > rarity_level > median_level, allowing actual Step3
  and Step5 output while retaining source-level provenance.
- Forced scoring atomically persists complete replacement snapshots per batch;
  strict duplicate loading retained, unprocessed/failed/unrelated rows preserved.
  Interruption and atomic-replace failure tests prove readable partial progress.
- Removed duplicate empty TestStep4Upload; restored nine integration tests. Added
  collection regression and Ruff F811 to prevent silently shadowed definitions.

Surprises flagged to user: previous suite passed despite fatal orchestration bugs;
old Step5 test explicitly demanded truncation contrary to AGENTS. Corrected those
expectations rather than preserving the broken behavior. Original repros already
proved causes, so exploratory hypothesis/instrumentation phases were unnecessary.

Verification: each regression observed failing before its corresponding fix.
python scripts/check.py on Python 3.11.16: Ruff PASS, 691 tests +34 subtests PASS.
No live database/model calls. README/Runbook show mandatory upload audit inputs.
Force mode intentionally trades per-batch full-CSV rewrites for crash-safe recovery;
ordinary scoring retains append persistence.

Publication correction: a source-only push inherited the upstream main destination
and advanced main to 01d5752. Preserved that commit on the intended PR branch.
GitHub rejected a lease-protected force rollback; restored the original source
tree with normal revert 287d3a7 (tree verified identical to dc98588), then reapplied
the fixes on the PR branch. No repository rules changed. Subsequent pushes use
explicit full source:destination refspecs and matching branch upstreams.

## 2026-10-16 — Sequential D1 adapter and offline Romanian evaluation

Implemented accepted plan using Matt Pocock TDD, implement, codebase-design and
code-review workflows. Base: origin/main 7ccddb9 after merged PR80. Work isolated
in /tmp/word-rarity-fixes on codex/d1-evaluation-adapter; original dirty checkout
preserved. No model loading/inference, database access or upload.

Delivered explicit inventory/evidence preparation, Unicode/family collision
splits, blind labels, optional local wordfreq export, strict System One scorer,
chat/frequency adapters, durable per-ID campaign records and CSV projections,
resume fingerprints, experimental Step2 opt-in, and offline paired gold reports.
D1 HTTP requests blocking/sequential; preflight requires already-loaded decision
instance, aborts on metadata changes; malformed distributions fail explicitly.
Human labels barred from evidence columns. Missing frequency remains censored
coverage, never automatically L5. Confidence means max class probability, not
calibrated accuracy. Existing chat default, Step5 and upload gates preserved.

TDD: observed red/green for adapter distributions/loading constraints, artifact
resume/incompatibility, dataset joins/collisions, evaluation metrics and CLI
integration. External HTTP and optional corpus mocked; real temporary files.
Architecture review found retry write amplification and quadratic ID validation;
regression reproduced 101 predictions.csv writes for 100 retries, fixed to <=2.
Evidence IDs now materialized once. Raw response payloads remain on disk rather
than accumulating in the campaign working set. DEX full-page cache size (~1.3GB)
was a surprise flagged to user and shaped streaming extraction.

Validation: Python 3.11.16, python scripts/check.py: Ruff PASS; 785 tests and
98 subtests PASS. Implementation/ADR/runbook/plan record known limitations:
authoritative inventory and human gold still needed; no live protocol/accuracy
claim; no fitted hybrid, calibration, weighted/subgroup reporting, or automatic
promotion. Next: freeze 150-word pilot/rubric, blind labels, then explicit live
smoke/ablations when RAM permits. Additional principles recommended: high
cohesion/low coupling, explicit dependencies, composition and reproducibility.


## 2026-10-21 — Exact-form/all-POS contract and offline frequency comparison

- Recovered PR81 f990e6c sources into isolated `build/d1/exact-form-code`; primary
  checkout main lacked experimental modules and contained unrelated dirty files.
- Read Matt Pocock TDD and project lessons; planner supplied read-only seam/source
  review. Red/green slices: CSV exact-form contract, nested label/identity rejection,
  scorer request target, rebus extraction, paired development report, offline CLI,
  source policy/hash checks and extractor provenance. Existing BatchScorer retained.
- Frozen150 exact targets /218 lexical contexts. All LOC entries and curated POS
  retained; inventory POS nonrestricting. No fabricated sense labels or added targets.
- Reused frozen wordfreq3.1.1; streamed12,728 rebus cache records, excluding60 target
  pages and147 non-ok records;114,689 unique definitions /1,280,002 tokens. Repeated
  full extraction yielded identical frequency CSV bytes.
- Compared37 clarified development labels, excluding113 opaque labels:29 observed
  each,26 paired,32 union; paired Spearman0.451(wordfreq)/0.536(rebus). No threshold
  fit or independent accuracy claim; rebus missing all4 L5 forms is material.
- Review found source-identity validation and extractor fingerprint gaps; regression
  tests demonstrated failures before fixes. Final Ruff +792 tests /108 subtests pass.
  Verified34 current/previous artifact, input and implementation hashes; original
  latest annotation import unchanged. D1 never loaded/contacted; tests simulate HTTP.
- Plan/results/docs updated: retain separate frequency signals, next independent
  held-out labels before thresholds/hybrid; no renewed172-context request. D1 later,
  sequentially, conditional on RAM. Implementation retained as a separate Git branch;
  primary checkout code left intact. No remote push or production upload.


## 2026-10-21 — Publish exact-form frequency evaluation

- User requested push and PR for `codex/exact-form-frequency-evaluation`.
- Confirmed clean implementation checkout at085e71d and open PR81 headf990e6c.
- PR base: `codex/d1-evaluation-adapter`; dependency explicit, avoiding duplicate
  adapter changes in the review. Includes implementation, comparison results and
  updated plan. Prior validation:792 tests /108 subtests and Ruff passed; no code
  changed since validation. D1 remains unloaded.

## 2026-10-23 — Independent40 blind round and frozen calibration

Prepared40 unseen forms/70 contexts, deterministic frequency strata, collision and
conservative family exclusions. Rebuilt rebus corpus excluding union190, fit only
37 clarified pilot labels; froze190 predictions before annotation. Rebus has no
observed pilot5: final boundary explicitly conventional. True blind public payload
and separate storage namespace; old answers intact. TDD public APIs/UI, then
format/review; note-clearing regression first failed and then passed. Ruff and795
tests/112 subtests passed; browser QA rating/context/notes survive reload. D1 not
loaded/contacted. Updated protocol/plan; held-out comparison awaits user's round.

## 2026-10-23 — Withdraw additional annotation workload

User clarified they will not evaluate another batch after the150-word pilot.
Withdrawn40-card round from required work; retained all artifacts/answers unchanged.
Plan now reuses150 existing latest labels, separates37 clarified from113 opaque
initial targets, and recommends fold-local calibration for internal comparison.
No new annotations requested, no AI estimates promoted to gold, no D1 load.
Documentation-only correction; no code/tests changed.

## 2026-10-23 — Frequency cross-validation on existing annotations

Implemented public CSV orchestration with existing frozen calibrator:37 LOO folds,
113 separate historical diagnostics, no mixed-rubric total accuracy. TDD red missing
module→green; added source-conditioned median red→green. Mutating held-out truth
does not alter its own prediction/baselines; opaque truth changes cannot affect CV.
Verified150 identities,37 train-ID exclusions, all hashes and metric arithmetic.
Matched26 MAE0.538/0.500; surprise: source-conditioned constant1 baseline also0.500.
Own source coverage29/37; rare coverage3/8 vs2/8. Explicitly report this selection
limitation; no frequency-only replacement. Added baseline diagnostic after initial
run without changing frequency predictions; retainedv1, finalv2. Updated report/plan.
Ruff +796 tests/112 subtests pass. No model calls/loading, no new annotation asked.

## 2026-10-23 — Baseline inventory and full150 scope clarification

Confirmed150 latest human scores,150 frozen legacy DB scores,150 original assistant
estimates and149 first-independent initial ratings.37 is the explicitly clarified
subset, not the number of available evaluations. Proposed operational comparison
on all150 with original/latest-label views and37/113 breakdown, explicitly retaining
mixed-target limitation. Prioritize frozen legacy/assistant comparisons, then
constant/frequency baselines and a small regularized combined-feature model using
fold-local preprocessing/fitting. No new benchmark or model executed in this Q&A;
no D1 loaded and no additional annotation required.

## 2026-10-23 — Full150 historical and learned baseline suite

User authorized all proposed baselines. Reused150 labels in two separate views;
added149 first-independent learned CV because original initial_level is exposed
round-final, not first response.449 folds, shared frozen source evidence; no D1.
TDD CSV seam: initial red→green; independent-view red→green; holdout label mutation
leaves its model unchanged. Optional sklearn extra and CI installation added.
Latest150 Ridge MAE0.533 vs legacy1.740; independent149 Ridge0.671 vs AI0.557 and
legacy1.685. Recommend Ridge experimental baseline, not production replacement.
Missingness selection remains material (25/29 fully missing forms rare).
Surprise verified: original-final median LOO has0 exact due75/75 boundary split.
Preserved initial two views byte-identical when adding independent149; finalv2.
Audit449 train exclusions, imputation/scaling, hashes, CSV arithmetic;797 tests
+112 subtests/Ruff pass. Reports, plan and stale annotation guidance updated.


## 2026-10-24 — Mandatory100% coverage baseline comparison

User correction: no unclassified forms in operational comparison. Extended the
existing CSV evaluation seam with source-specific missing-training-group lower
median fallback; empty subgroup or unavailable threshold model uses global training
median. All calibration excludes held-out labels. Primary operational summary
requires complete integer1–5 predictions; raw abstentions retained diagnostically.

TDD red: missing completion columns; green. Next red: missing route summaries;
green. Regressions cover missing-group vs global fallback, missing model, zero/blank,
all-missing data, no held-out-label leakage in3 views, full-denominator MAE and
preservation of source predictions. Ruff +800 tests/115 subtests pass.
449 folds run offline. Independent script and planner audit verify support, medians,
completeness, arithmetic, hashes and unchanged old prediction columns.

Latest150 MAE: wordfreq+fallback0.520, Ridge0.533, rebus+fallback0.680; all150 scored.
Fallback counts49/40, all learned4. First-independent149:0.624/0.671/0.805.
Surprise flagged to user: wordfreq wins MAE by only2 aggregate error points while
Ridge has fewer large errors and wins the clarified37 slice; no broad winner claim.
Recommendation: simple complete wordfreq baseline, Ridge challenger; next robustness
checks on missingness alone and lexical families using existing labels. No new user
annotation, D1 loading/inference, production change, upload or push.
Artifacts: build/d1/complete-coverage-baselines-2026-10-24/. Report and plan updated;
prior output directories preserved. Changes maintained in exact-form-code clone;
root's unrelated dirty work preserved.


## 2026-10-24 — Presence-only and grouped robustness checks

Implemented at existing full-pilot CSV seam: source-specific presence medians,
ordered two-bit presence-pattern median, global train median for unseen patterns;
optional exact-reference groups CSV with complete group exclusion before all fits.
Fail-fast group validation includes each label view. Per-form artifacts retain
held-out group/members, training support and complete integer scores.

TDD red/green for missing presence columns, then grouped API. Regression checks:
family-wide label changes cannot alter that family's fits; singleton equivalence;
source-bit identity, numeric-magnitude invariance, unseen patterns, invalid maps.
Ruff +804 tests/122 subtests pass.898 prediction records independently audited,
including group support, medians, Ridge train preprocessing, metrics and hashes.
Planner review found no actionable defect.

Frozen8 pair groups: original6 preserved, cover/discover and Europe-related links
added using dictionary evidence. Candidate iț/ițar link not established by exact
cached meanings; excluded rather than merging by prefix. Latest142 groups,16
paired forms; first-independent142 groups,14 paired forms. Grouped426 unique
training exclusions across3 views,449 per-form records; LOO449 more.

Latest grouped MAE: wf+fallback0.520, Ridge0.533, joint-presence0.587, rebus0.693;
source-presence0.767/0.867. Numeric values help; only16 forms exercise different
training sets. Surprise flagged: joint-presence matches Ridge0.664 on first149;
more complexity not consistently useful. No production-quality claim.

Report/plan updated: retain complete wordfreq baseline, Ridge comparator; next
freeze offline scorer/config and shadow-export full inventory with provenance.
No parameter search, extra human annotations, D1/model calls, production upload,
remote push. Artifacts build/d1/robustness-baselines-2026-10-24/; previous results
preserved. Root unrelated changes untouched; docs/logs mirrored from code clone.


## 2026-10-24 — Frozen offline wordfreq scorer and full inventory CSV

Implemented plain CSV freeze/score APIs, two lazy CLI handlers and optional pinned
wordfreq extra. Kept FrequencyScorer's old abstaining behavior. New workflow binds
source to exact inventory and corpus, freezes config digest/support/thresholds,
records every score's frequency/route/version, preserves all IDs/POS and publishes
atomic staged outputs without overwriting. Runtime does not refit.

TDD red/green: source-policy/corpus provenance, freeze/replay API, CLI command.
Negative and edge tests: corrupted metadata/config, wrong inventory/version,
malformed frequency never becoming fallback, duplicate/invalid labels/IDs,
no missing/no observed training examples, threshold equality, diacritics and
repeated POS. Ruff +811 tests/137 subtests pass; architect found no actionable flaw.

Frozen on latest150:101 observed/49 missing, fallback4/global median2. Source
values equal previous experiment for all150. Config version8f3061e2332cf9d6844ff4ea9dabd4fd23111c04b713a8a0cde886a23c82e0cc.
Full saved inventory77,698 rows/75,147 forms:11,610 direct,66,088 fallback85.06%.
Histogram1..5=972/6283/4355/66088/0. Surprise flagged: fallback dominates compared
with pilot32.67%; positive frequency floor exceeds rare thresholds, so no5.
Do not promote or manufacture a histogram; keep shadow baseline, prioritize
additional evidence for missing/rare forms. Plan and ADR updated accordingly.

Actual CLI run and byte-identical replay blocked requests.Session.request and
psycopg.connect. Independent audit checked all scores/identities/routes/support,
same-form POS consistency, hashes and summary arithmetic. No DB access/write,
D1 loading/inference, production upload or remote push. Artifact directory:
build/d1/offline-wordfreq-2026-10-24/; tracked config in configs/. Root's unrelated
changes preserved; docs/logs/config mirrored from implementation clone.


## 2026-10-24 — Local source audit for fallback4/5

Read-only audit of classifier/generator-rebus/propozitii-nostime local artifacts,
using Matt Pocock research skill/background source researcher. No product code,
config, frozen scores, DB/API or model loading changes.66,088 fallback rows =64,226
forms. LOC covers all.12,728 DEX payloads streamed/hash-checked; frozen1,273,283
corpus tokens and190 prior counts reproduced. Initial span-count check found one
empty structural span; retained for exact compatibility, zero token effect.

Broad-cache exact-query pages7,334 rows, outside-own-page mentions13,991. Added117
prior-review snapshots: combined pages7,375 rows, union positive evidence18,769
rows/17,898 forms;47,319 rows lack both. Supplemental snapshots give all49 pilot
missing-wordfreq forms raw lexical material. Query match is not sense validation.

Validated traps: menu labels trigger regional/archaic HTML regexes; lexical page
hints can describe another meaning/reference. Generator rarity is inherited and
43,890 exact-match rows disagree with classifier legacy snapshot. Installed ro
wordfreq has no large list; curated/generated clues are not independent use counts.
Minimal CASA status-ok HTML41chars has unverified provenance; not silently removed
from the frozen corpus. Source researcher/count scripts independently cross-checked.

Tail49 latest existing grouped predictions: constant4 MAE.653,severe2; presence
pattern.592,severe6, only16 correct of29 predictions5. Gain vanishes on first
responses. Reported to user; no absence→5 rule justified. Recommended uniform
sense/POS-aware raw-source extraction, then one small interpretable fallback test
on existing labels, preserving100% coverage and unknown→4. Eleven tail labels are
2/3, so do not force a binary4/5 target. No extra annotation needed for this step.

Saved full/combined evidence CSVs, source ledger, scopes, diagnostics, verification
and reproducible scripts under build/d1/local-source-audit-2026-10-24. Verified
77,698 identities, hashes, summaries, all49 raw snapshots and merged coverage.
Updated research note, plan and evaluation guide; root docs/logs mirrored. No
production tests rerun because classifier code/config unchanged. No remote push.


## 2026-10-25 — Local evidence implementation preparation

Read lessons and Matt implement/TDD/code-review instructions; planner/architect
subagent inspected local HTML and evaluation seams. Proposed two public CSV
boundaries; explicit confirmation requested per TDD skill, pending. No tests or
production implementation started before confirmation. Predeclared one depth2
median-leaf fallback and leakage controls in local-fallback-2026-10-25 protocol.
Structured headings support exact forms/explicit inflections/all POS; redirects
stay unresolved, parent tags inherited. Fold-fitted wordfreq required to avoid
using all150-trained frozen configuration in held-out metrics. Plan updated with
pending implementation, not claimed results. No D1, DB, frozen artifact changes.

## 2026-10-25 — Local lexical evidence implementation and experiment

User confirmed both CSV test seams. Vertical TDD: exact/all-POS source export;
scoped/inherited tags and exclusion guards; inflections/multiple headings/redirects;
input hashes/schema/identity and atomic output; LOC gender/transitive codes;
CLI offline integration. Evaluator agent used TDD for fold-local thresholds/tree,
unknown→4, complete coverage, group-label mutation invariance,4/5 metrics and strict
artifact contracts. Two modules and offline commands; frozen scorer untouched.

168 sources/134 pilot forms;150 evidence rows,123 aligned (42/49 tail),7 tail unknown.
Predeclared depth2/minleaf5 tree evaluated on latest150, original150 and first149.
Latest MAE.520→.500 but severe11→12 and clarified37.568→.595; first149.624→.671.
Tail predicted5 precision13/24=.542, false5=8human4+3human3; only mention-count
feature selected. Recommendation: keep frozen4; investigate independent running-text
corpus coverage/provenance, no extra annotation or pilot tree search. Report/plan/ADR
updated. Full826 tests/157 subtests +Ruff pass; HTTP/DB blocked in integration/run.
Independent code review and final artifact verification next. No D1, DB or push.

### 2026-10-25 — Review fixes and final verification

Spec review passed. Standards review found bare mention CSV lacked corpus contract;
added mandatory schema/policy sidecar, input/ref hashes, corpus→ledger binding and
per-row agreement with audited derivation. New public-export TDD regression slices.
Independent artifact reviewer found plural-only ițar/zar sense alignment defect;
added explicit number gate, literal plural/invariant witnesses, child singular
scope override and nonexclusive preference handling. RED→GREEN regression;19
sense rows corrected (16 distinct pairs), no change to the three prediction CSVs.

Final832 tests/173 subtests and Ruff pass. Independent audit449 folds/126 trees/
36 metric slices/168 source hashes passes. Guarded real CLI replay457 data artifacts
byte-identical. Frozen model/input/export hashes unchanged. Final artifacts in
local-fallback-2026-10-25/evidence-final andcomparison-final; manifests, projection,
protocol, verifier and replay scripts retained. Plan/report/ADR updated. No open
review findings. No D1, database access, production promotion or remote push.


## 2026-10-25 — Romanian running-text corpus access and licence investigation

Used Matt research skill plus background primary-source researcher. Inspected
CoRoLa, Leipzig, SETIMES, ParlaMint, FineWeb2, CulturaX, OSCAR, CC-News, roTenTen and
wROdfreq. Bounded anonymous probes verify FineWeb2 metadata/files/range/viewer,
CoRoLa frequency ZIP segments, Leipzig exact-word API and SETIMES archive range.
No full corpus download, gated-term acceptance, provider contact, D1 or DB access.

Recommendation: bounded cross-shard FineWeb2 coverage experiment, recent crawl
slice separately; ODC-By+Common Crawl rights recorded. CoRoLa optional eligible
NC diagnostic. Surprises: OSCAR explicitly suspended, current full ParlaMint lacks
RO despite project existence; FineFreq counts characters, not words. wROdfreq data
binaries/licence not verified. New Common Crawl data is not automatically independent
of wordfreq. No measured new inventory coverage or 4/5 improvement claimed.

Research note and plan updated; protocol keeps all66,088 rows/64,226 forms, existing
150-label strata, fold-local calibration and unknown→4. Frozen scorer/config/export
unchanged. Documentation-only checks; production tests not rerun. Probe receipts in
build/d1/romanian-corpora-research-2026-10-25. Root mirrors receive only new sections,
preserving divergent historical logs. No remote push.

Independent research review: no blocking source/licence findings. Clarified observed
vs valid uses, unverified prefix recency and sample-only inference; require row-group
sizes/selection probabilities before extrapolation. Markdown diff checks pass.


## 2026-10-26 — FineWeb2 implementation preparation

User authorized bounded TDD experiment,100k examined docs or1GiB transfer, lowdisk,
150-label comparison; no D1/DB. Read lessons, implement/TDD skill and planner/architect
instructions; background planner reviewed architecture. New HTTP→CSV seam confirmation
pending; existing CSV evaluation seam retained. No tests or production code written.

Disk57GiB free at start. Installed pyarrow21.0.0 into existing active-clone venv via
uv --no-cache (29.8MiB reported); conservatively reserve40MiB inside total1GiB. Prepared
input inventory/shard snapshot and protocol under build/d1/fineweb-2026-10-26. Planned
durable pre-request reservation, strict206 range checks, sequential sampling across
20shards,5GiB free-space floor, sample-only frequency claims and fold-local comparison.
No corpus downloaded, model loaded or database accessed. Await seam confirmation
before RED→GREEN implementation, per explicit TDD skill requirement.


## 2026-10-27 — FineWeb2 bounded implementation and experiment completed

User confirmed HTTP→CSV andCSV→comparison seams. VerticalTDD; source/sequential
transport/evaluator andtwoCLIcommands. Optionalpyarrow21.0.0 pinned. Stricttransfer/
docattemptreservations,resumeidentity,5GiBdiskfloor,64MiBrange/128MiBdecompression
limits, exacttokens/dedup/sourcefilters,completeinventoryCSV andtemporalstrata.

Review found realRequests Session redirectdrain despiteallow_redirects=False;
headers-firstHTTPAdapter transport plusrealResponseregression. Checkpointintegrity
anddisk-recoverypublication regressionsfixed.860tests/200subtests+Ruff pass; no
remainingblockingstandards/specfindings. Samplingdescriptiveonly; no numeric
wholecorpusinclusionprobability claim.

Run100,000docs/20shards:385,836,138bytespayload,436,626,538charged incl40MiBdependency
reserve;1080requests/0pending.70,255primarydocs/35,932,359tokens,olderseparate.
No fullcorpuscache; experimentartifacts~180MiB. Full77,698rows exported. Missing
66,088rows:25,211observed,12,110supported. Pilotmissing49:24observed,8supported,
noneof8human5. Thusminimum10trainingrows nevermet; all449candidatepredictions
identicalbaseline. Latest150MAE.520/11severe; tail49.653/2severe; first149.624/13.
Tail4vs5all4,19/38correct; no validatedimprovement. No posthocfloorrelaxation.

Label-blind20form+8pilotconcordanceaudit confirmedwebnoise/copiedpassages/brands
andoldpublicationrecentcrawl. Recommendkeepfrozen4; CoRoLaeligibleNCfrequency
lookupnext, morecleanrareclasssupport beforecalibration; qualityhandlingbefore
largerwebsamples. No newuserannotation,D1orDBaccess.

Independent sourceartifactaudit and449fold/36metricrecomputationpass; baseline
paritywithpreviousrun. Realcompletedsource replay underHTTP/DBblocks byteidentical.
Frozeninventory/input/scoreshashes unchanged. Researchreport,plan,guide,ADR updated;
rootmirrorsappendonly. Localcommits; no remotes modified.


## 2026-10-28 — CoRoLa noncommercial exact-form experiment

- User authorized noncommercial research; reused approved CSV seams and Matt TDD/
  implement/review workflow. Task-start baseline a02963f; code commit abd5554.
- Pinned protocol before counts: count≥5, minimum10trainingforms/twolevels,
  grouped monotone fallback for wordfreq-missing forms; otherwise4. No tuning.
- Downloaded114,091,202-byte ZIP, verified publishedMD5; extracted only23,732,979-byte
  lowercase word-form TSV, verifiedCRC/SHA. Local campaign~141MiB, free~88GiB.
- Parsed1,813,746entries, denominator637,764,339. Surprising distinction: published
  filtered-list token total is smaller than headline corpus size; use exact listsum.
- Exported77,698IDs. CoRoLa coverage144/150; latesthuman5=16/22observed,10supported.
  Missing-wordfreq49:43observed,35supported including7human5. Inventorytail66,088:
 49,464observed,37,614supported. Preserved allPOS and original labels.
- New source/evaluation CSV adapters; private grouped engine shared withFineWeb.
  No production scorer integration. RED/GREEN for source integrity/counts/normalization
  and public evaluation support/group-label invariance. Full871tests+211subtests,
  Ruff and two-axis code review pass.
- All3labelviews compared at100%scorecoverage. LatestMAE.520→.533,severe11→13;
  first-independentMAE.624→.617,severe13→15; originalfinalMAE.707→.700,severe18→19.
  Latest6changes4→5:2corrections,2newone-levelerrors,2newtwo-levelerrors.
- Independent stdlib verifier recomputed rawsource/projections/coverage,449folds,
  554fittedmodels with independentDP,36metricslices. All449baselinepredictions
  matchpriorFineWeb; frozenconfig/scores/inputs unchanged. HTTP/DB blocked offline.
- Recommendation: keepwordfreq+4; next local diagnostic audit9changedforms plus
  ata/carter/dorian; no newannotation or thresholdsearch. RestrictsourceandderivedCSV
  tolocalresearch. Updated report/plan/ADR/runbook; mirrored docs to rootworkspace.
- No D1 loaded, DB access/writes, remote push or PR. Artifacts:build/d1/corola-2026-10-28/.


## 2026-10-28 — Local CoRoLa divergence audit

- Audited9cross-view divergences plusata/carter/dorian using saved evidence only.
  Produced12-case CSV ledger,35fold diagnostics, raw lexical witnesses, human-history
  linkage, saved-context extracts, case-frequency diagnostic and492input hashes.
- Read case-preserving member inside existing ZIP locally, no newdownload; all12
  target sums match primarylowercase counts. Surprising member-total difference2725
  confirmed independently; primarydenominator/scoring unaffected, cause unknown.
- Found exactcount collisions20antereu/diorit withlabels3/5 and18clevetitor/xilem
  withlabels4/5; fold cutoff instability is not evidence of heldout-label leakage.
- Existingratings resolveantereu3,sezisa3,ițar4,ata5,carter5. Preserve opaque
  labels/provenance; no synthetic per-sense labels or requests for further review.
- Raw sources explicitly attestantereu/sezisa/ata while prior lexical extractor
  leaves themunresolved. Ata requires target femininePOS/atu-source relation,
  never ață accentfolding. Evidence extraction improvement is separate from scoring.
- CoRoLa carter93.1%/dorian98.9%uppercase; savedFineWeb shows names. No corpuswide
  namefraction inferred. Hipochinezie10/12uppercase refutes blanket casing exclusion.
- Independent auditPASS:492hashes,12cases,35folds,16witnesses,bothZIPmembertotals,
  labelminima/countreconciliation. No productioncode changed; fullsuite not rerun.
- Updated report and plan; next general lexical evidence repair + provenance and
  separate ambiguity metadata. Keep frozenwordfreq+4; no threshold tuning or
  per-wordexceptions. NoD1, DBaccess, newannotations, remote push or PR.
- Artifacts:build/d1/corola-divergence-audit-2026-10-28/. Rootdocs mirrored; logs
  append-only and existingsource/score/input hashes verified unchanged.


## 2026-10-28 — Source-scoped lexical variants, evidence-only TDD repair

Implemented in build/d1/exact-form-code on codex/independent-form-benchmark.
Public CSV TDD: explicit declarations, target POS/gender, usage/number scope,
dictionary/entry witnesses, negative ambiguity cases; new variants ledger and
additive sense provenance. Real-source replay exposed closing delimiter + etymology
in one HTML node; RED/GREEN fix. Spec review exposed conflicting raw-meaning POS;
RED/GREEN fix, review closed. Standards review had no actionable findings.
Final checks: 880 tests + 220 subtests, Ruff, independent source/hash verifier PASS.
150 forms / 169 source records; 14 new exact records / 12 distinct form–sense pairs;
123→127 aligned forms, tail 42→45/49. All 978 old exact senses retained.
Four changed evidence forms: antereu, sezisa, ata, văietare. 1,150 protected input
hashes unchanged. No new evaluations, scoring, network, D1 or DB access.
Final campaign output: build/d1/lexical-variants-2026-10-28/evidence-reviewed/;
verification-reviewed.json. Earlier output candidates retained, not authoritative.
Plan/report/ADR/runbook updated. Retain frozen wordfreq+4; use evidence for
explanations; unsupported formats and robust 4/5 separation remain. No push/PR.

## 2026-10-29 — Publish accumulated offline work; map code before Omni target update

User requested push/PR of local commits plus reproducible Graphify map, then switch
active evaluation target to installed d1-omni-2b. Active implementation checkout:
build/d1/exact-form-code, codex/independent-form-benchmark; PR stacked on existing
codex/exact-form-frequency-evaluation (#82) because offline experiment dependencies
were still local. Historical scores/results retained.
Graphify tools advertised but list_repositories/graph_stats returned Unknown tool,
including retry after user plugin mention. Hosted connector needs no Homebrew;
service/index readiness unresolved. Created/validated repository Graphify skill,
installed copy at ~/.codex/skills/graphify. Clearly labeled local AST fallback:
126 tracked Python modules / 381 import-site edges; complete JSON, focused Mermaid,
source hashes, regeneration/staleness/impact commands. Pre-model snapshot saved
before invocation/test edits; post-change graph regenerated. No runtime call claims.
Read-only LM Studio inventory confirmed Omni decision/lfm3/F16, no loaded instances.
Updated active model examples/fresh campaign names; generic adapter unchanged.
Offline tests verify Omni identity, no POST while unloaded, sequential requests,
and rejection of old-model campaign reuse without file changes. No inference/load,
DB operations, score updates or new annotations. 883 tests + 220 subtests, Ruff,
graph freshness, skill validation PASS; all 1,150 protected file hashes unchanged.

Published PR #85: https://github.com/fabian20ro/rarity-classificator/pull/85,
base codex/exact-form-frequency-evaluation (#82). Two-axis current-delta review
passed with no findings; historical lexical correction already reviewed.
Generated JSON graphs marked generated for readable PR review.


## 2026-10-29 — Generate actual Graphify graph from user checkout

Used ~/git/graphify at 0a8cd4e1 (0.9.97); uv frozen runtime-only dependencies in
isolated build environment. Source checkout unchanged. Code-only extraction,
GRAPHIFY_BACKEND=none, no-label clustering; no semantic LLM pass or model calls.
Saved build/d1/graphify-2026-10-29/graphify-out: JSON, interactive HTML, report,
manifest and local-run provenance. Final 2,119 nodes / 6,057 edges / 87 communities.
131 code files scanned; pyproject.toml and thin __main__.py yielded no symbols.
Verified unique IDs, edge endpoints, D1Scorer query and incremental 130-unchanged /
1-added-file extraction. Added reproducible scripts/graphify_local.sh, updated skill
and docs. No D1 load, DB access, score/evaluation changes. Local CLI works despite
hosted plugin Unknown tool; retain distinction and extractor coverage caveats.


## 2026-10-30 — Consolidated 1,000-form / 50-review plan

Published a focused successor plan: exact-form/all-POS evidence, sequential Qwen/GPT
pilot on existing150, frozen cascade with100% score coverage, severe-error/excess-loss
gates, causal audit and at most50 user review cards. Separated prepared candidates
from new model/human validation; retained baseline and explicit unknown confidence.
Added aggregate severity/sample snapshots; kept CoRoLa-derived counts local.
Documentation-only branch stacked on#85; unrelated local code/artifacts preserved.
Verification: cross-checked snapshots, plan links, scope and whitespace; no new model
inference or DB writes. Implementation/testing of proposed stages remains pending.


## 2026-10-30 — TDD exact-form evidence audit on independent 1,000

Implemented public CSV audit + thin CLI, reusing lexical/form exporters. RED/GREEN
covered full identity/POS membership, missing sources, source-scoped parent chains,
hashes and manifest provenance/revisions. Review found empty provenance could bypass
checks; regression added and fixed. 10 new tests/21 subtests. PR-isolated full check:
893 tests/241 subtests + Ruff PASS; byte-identical offline replay PASS.

Local run:1000forms/1146IDs;137exact-querysources,801absent,62wrongspellingexcluded.
130forms with usable contexts (121allLOC-POS sourcebounded,9partial),7source-backed
withoutusablecontext;515usable/418unaligned/1unknownPOS contexts. All1363protected
files unchanged. Independent audit rejoined original frequency sources; scores intact.
Surprise: source availability is much narrower than total frequency-signal coverage;
870forms still lack usable lexical contexts. Next: independent150judgepilot with
explicit missing-evidence strata; no new human review, models or DB writes this stage.


## 2026-10-30 — Reusable sequential Qwen judge pilot (GPT deferred)

Implemented CSV collection/comparison over existing campaign/Outcome seam; strict
JSON/identity/model validation, durable native failures, explicit baseline fallback,
no fabricated confidence. Thin CLIs, fixed provider options/runtime hashes, no DB
integration. TDD public seams:16new tests/43subtests; full909tests/284subtests and
Ruff PASS. Architect caught malformed-message/options mutation issues before inference.

Initial Qwen150:150native,7severe/excess11 versus baseline11/14; withoutsense24 worsened
2→5severe. Discovered older formatter omitted218existing curated contexts/95forms.
Systematic merge, allPOS/restrictions/source provenance. Further review found five
reviewer clauses inside meaning prose; stopped first correction at30completed records,
retained it without quality analysis. Explicit complete218row projection removesonly
those clauses,213meanings unchanged, source/identity/POS checked; originals preserved.

Final corrective150:150native,5severe/excess9,145within±1; exact80,MAE.527. Initial7/11
retained;12scorechangesallamong95changedinputs,55unchangedidentical. True4/5 severe5→2;
missingwordfreq2→1. No-context19 regresses1→3severe/excess1→6. Top8 recovers4/11baseline
severe versus1evidence-only,4falsealarms. Bothpairedbootstrapintervalsincludezero.
Correction is label-exposed development evidence, not independent validation.

Sequential Qwen-only, RAM guard beforeeachcall, preexisting instance preserved.
Finalminmemoryproxy2.94GiB/OSfree16%,~14.5minutes;0reasoningtokens. Independent audit
and offline replay PASS;1721protectedfiles unchanged. Rawtext/records stay local,
aggregate reports/receipts published. No newratings,D1/GPTclassification,DBwrites.
Plan: retain operationalwordfreq+4; Qwen diagnosticcandidate. NextcomparableGPTpilot
uses same finalCSV/prompt; concreteprovidercompatibilityuntested. Address870/1000
missingcontexts before blanketrollout; nocertifiedconfidence or automaticpromotion.


## 2026-10-31 — GPT-through-Codex150 pilot and three-way comparison

No APIcredentialconfigured; used existing Codex login viaofficialCLI0.166.0,
gpt-6.1-sol/low requested. Syntheticpreflight found ignored option and persistent
generic managedwrapper/tools; retained attempts, inspected assembledcontext and
reportedconfiguredidentity/wrapperlimits insteadofclaimingrawmodel-onlyequivalence.
No taskhistory/gold in context. SamefinalQwen evidence/rubric/schema; onefresh ephemeral
session/form, minimalenvironment, readonlychild, rawreceipts beforeparsing. Modeltools
availablebutzeroobserveduse; unknown/tool/warning eventsquarantineentirecampaign.

TDDnativeCSVcollector reusescampaign/Outcome/comparator, no fabricatedHTTPresponse or
confidence.6newtests19subtests; full915tests303subtests/RuffPASS. Reviewcaught stderr
warningsaccepted andmalformeditemmaskinglater tool; regressionsRED/GREENfixedbefore
anytargetclassification. All150completednatively,0fallbacks,~13minutes,149nonoverlap,
150uniquethreads.2092protectedfilesunchanged; replaywithprocess/network/DBblocked and
independentraw-event/metrics/bootstrap/triageauditPASS. No Qwen/D1/localmodelloading,
newhumanratings,scoreoverwrites orprojectDBwrites.

GPTsevere3/excess3/within1=147, versusQwen5/9/145 andbaseline11/14/139. AllGPTerrors
distance2; exact77,MAE.507. Rescues10baseline/new2; rescuesall5Qwen/new3. GPTsevere:
carter5→3,catalige4→2,târfă3→1. No severeintersectionQwen/GPT on150; notoracleensemble.
Top8GPTfinds6/11baselinesevere with2falsealarms versusQwen4/11/evidenceonly1/11.
True4/5severe2likeQwen,baseline5. Missingwordfreq49 GPT2tiesbaseline,Qwen1.
No-context19 GPT0,Qwen3,baseline1—but17/19common1–2 andonly2withoutwordfreq; target
newno-context870has764withoutwordfreq. GPT-vs-QwenCIsincludezero; noindependentgold.

Planupdated: GPTprimarysemanticresearchcandidate,Qwendiagnosticcomplement; baseline
operationalunchanged. Nextprepare1000evidenceCSV/freezerouting andcheckofflineonexisting
predictions, thennewsequentialcampaign/causalaudit/max50reviews. No newpromptsearch.
Aggregateartifacts+verificationpublished; rawlexicaltext/processreceiptsstaylocal.


## 2026-10-31 — Frozen conflict policy, sequential1,000 GPT and31 Qwen

User authorized fixed rules checked on150, GPT on frozen1,000, Qwen only important
conflicts, maximum50 cards, plan/PR update; no DB. Worked in isolated risk-plan-pr
checkout. TDD public CSV seams: audited sources→judge inputs; label-free predictions
→routes/review queue. Added strict immutable evidence projection and conflict policy;
blind review supports missing senses without fake meanings and separate storage.

One policy, no threshold sweep: pilot12 Qwen routes,13 eligible; top8 captures6/11
baseline severe and2/3 GPT severe. Misses carter/in for baseline,carter for GPT;
no word-specific exception or Qwen veto. Inputs1,000 forms/1,146 members;130 with
contexts,870 missing;764 missing both contexts/frequency. Same pilot prompt/schema;
GPT-6.1-sol low configured through Codex, fresh ephemeral sessions, no reference
scores/frequencies/other predictions in requests.1,000 native valid then31 Qwen
native valid, zero fallback.171 initial gaps≥2;11 Qwen–GPT gaps≥2;50 fixed cards
(20general/30stress,12with contexts/38explicitly missing). No new gold labels;
121 eligible conflicts remain beyond budget, rest uncertain rather than certified.

927tests+330subtests/Ruff PASS. Independent audit and process/network/DB-blocked
replay PASS;1,000 unique sessions/999 nonoverlap checks and Qwen-after-GPT;
4,456 protected files unchanged. GPT93.67min,Qwen2.51min; Qwen minimum RAM proxy
2.85GiB/OS15%. Preexisting Qwen preserved; no D1 or DB writes. Surprises: existing
manifest helper allowed missing implementation provenance (new adapter fails closed);
Qwen within-one agreement is insufficient to discard initial conflict. No further
human round silently added. Next: import this≤50 round and audit confirmed causes;
no production promotion or whole-inventory regeneration yet.


## 2026-10-31 — Completed50 imported and compared without new inference

Imported synchronized Sites export:50 exact frozen IDs,142events,2notes,3net score changes; pilot150 separate. Immutable local CSV artifacts/manifest at build/d1/review50-2026-10-31. Baseline13severe/excess14; GPT19/excess25 on50. Qwen only12 paired: baseline7/GPT3/Qwen3, costs8/5/5. No-context38 baseline6vsGPT16; human4/5n15 baseline1vsGPT14. Audited62 saved model notes; Qwen explicitly substitutes otel with oțel; missing POS/sense coverage and qualifier scope remain targeted hypotheses. All4456protectedfiles unchanged; independent verification and Ruff927tests+330subtests pass. No calls/models/DB writes. Recommendation: retain baseline; audit lexical evidence before one bounded, predeclared experiment; no extra human round, automatic production promotion or claim about950unreviewed. Raw evaluations and CoRoLa remain local; aggregates and reproduction scripts go to PR86.


## 2026-10-31 — exact-form spelling/POS evidence repair and bounded paired experiment

- User scope: TDD general lexical corrections; limited existing150/review50 experiment; preserve all labels; no new human round or classifier DB writes; update PR86.
- Confirmed CSV seams reused. Added exact MDA headword extraction with source receipts, literal/inflected/variant spelling relations, gender-aware missing-definition POS, refreshed curated coverage. No per-word rarity patches.
- RED→GREEN: missing ceruit adjective/ozene neuter; source numeric reference misparsed as clause; contradictory literal spelling. Additional negative/scope/merge regressions. Spec review caught numeric-fragment bug before inference; standards had no blocking findings.
- Regenerated content changed40/150,4/50; seven pilot forms shed affix-only senses under common audit projection. Still19/150 and38/50 without definitions. All scores immutable.
- Frozen30, two fresh arms,60 sequential configured GPT6.1-sol-low sessions, same prompt,10 identical repeat controls. Pilot0/19→0/19 severe; review4/11→3/11 solely from identical-input control prășit2→3. Actual interventions0/14→0/14 and3/6→3/6; no demonstrated reduction. iț5→4 remains within1.
- Retrospective complete-cohort context gate:4/150 and9/50 severe, but reference4 review subset worsens0/9→2/9 vsbaseline. Keep operational baseline; next suggested corpus-supported gate offline on existing predictions, no fresh labels/models.
- Sandbox prevented first Codex initialization before any thread/output. Failed receipt preserved v2; same selection/inputs collected v3 under approved escalation. No repeated model trials from initialization failure.
- Verification: Ruff932tests+344subtests,60unique sessions59nonoverlap,4468protected files unchanged,138artifacts byte-identical replay with model/network/DB blocked. No local model loaded. Implementation a196520; report/scripts/plan in docs/research/2026-10-31-evidence-repair and docs/plans/2026-10-30-1000-form-risk-review.md.


## 2026-11-01 — offline lexical/corpus gate for large reductions

- User requested existing sources only, separate150/50 and rare4/5, immutable scores, zero LLM/DB. Used no subagents in deference to no-LLM scope.
- Frozen exact-form-reduction-gate-v1 before comparison: accept only baseline−GPT≥2, known POS definition coverage, FineWeb2(5counts/3docs/2hosts) OR CoRoLa≥5. Baseline otherwise; no fitting/threshold search. TDD at approved label-free CSV seam, sources verified by existing corpus validators.
- Full coverage150/150,50/50. Accepted8/9 and11/49. Baseline→candidate severe11→9 and13→10; excess14→12 and14→13. Failed prespecified rare-class criterion: true4 severe2/21→3/21,0/9→2/9; true5 severe3/22→3/22,1/6→2/6.
- Surprise: corpus contributes zero decisions beyond lexical gate; CoRoLa supports57/58 proposed large reductions, so attestation does not constrain commonness. FineWeb supports37/58. No thresholds altered after results. Per-family/fold diagnostics retain group structure; no new CV claim.
- Recommendation: retain baseline, stop this tuning cycle on reused labels. Next engineering candidate: immutable human scores as exact-form overrides in a separate offline inventory export, baseline elsewhere, explicit provenance/provisional flags; no DB upload or new user round here.
- Verification: Ruff936tests+354subtests;4662protected files unchanged;8gate artifacts byte-identical replay; independent label/arithmetic checks; process/network/DB paths blocked. Local artifacts build/d1/reduction-gate-2026-11-01; aggregate research report and updated plan for PR86.


## 2026-11-01 — conservative full-inventory export, human priority

- User requested full CSV, human ratings first, frozen baseline elsewhere, provenance and separate conflicts; no LLM/DB; update plan/PR86. No subagents invoked.
- TDD approved CSV seam: initial missing-module RED, GREEN exact-form/POS priority, model-only diagnostics and negative integrity/replay cases. Immutable source catalogs; no score averaging or accent restoration; conflicting human references fail closed; atomic new directory.
- Export77,698IDs/75,147forms;200humanforms→233rows;77,465baseline rows unchanged. Numeric overrides117rows/99forms. Preserve original ratings and baseline configuration; human equality is not independent accuracy.
- Reconciled1,331historical model observations,813conflicts across653forms:99baseline-human(23severe),714model-candidate(160severe). No model score controls output.
- Surprise: mandatory L1 checks already failed for the original baseline. Candidate Jaccard.0323538, anchorprecision.0821918, recall.5625; baseline.0317979/.0816092/.5546875. Same existing thresholds. Local snapshot2,500L1 IDs and128seed anchors; seed precision is not population accuracy. Structurally valid candidate, not upload-ready.
- Verification: Ruff940tests+363subtests; all77,698rows independently reconciled;10byte-identical replay artifacts;4,688protected files intact. Corrected verifier reporting counter polluted by empty defaultdict keys before publication; exported scores unaffected. No LLM/process/network/DB path used in runner/replay.
- Local build/d1/conservative-export-2026-11-01; publish code/aggregates only. Next offline audit L1 divergence and anchor provenance/coverage, not threshold relaxation or another user review. DB remains untouched.


## 2026-11-02 — offline L1 divergence and incomplete-anchor audit

- User scope: explain why original baseline also fails; preserve scores, no LLM/subagents/DB; update plan/PR86. Research script only, no operational changes.
- All77,698 local IDs/spellings/POS align. Jaccard upper bound972/2500=.3888 (<.7); anchor precision upper bound128/870=.147126 (<.8). Even400anchors only allow.45977. Unlisted positive-seed words are not validated negatives.
- All128unique anchors in inventory (130lines, lună/mare duplicates already deduped). Baseline71L1,54L2,1L3(stilou),2L4(prună/ședea missing frequency). Candidate adds human ou to L1. Most seed misses are only1level, unlike primary >=2 objective.
- Historical snapshot fails its own anchor gate:19/128recall, .007612precision. Journal dates capture before Feb15 uploads; later saved rebalance differs53,763scores. Feb20 remap+77,698 verified across whole inventory with saved uploaded receipts; no inference about live DB IDs/state.
- Snapshot1,783form-level inconsistencies; deduplicating POS barely changes Jaccard(.031798→.032832). Against existing150: snapshot76severe/excess139, minimum-over-POS74/131, fitted baseline10/13; review50:13/18,12/17,13/14. Fitted vsOOF distinction retained. Human candidate agrees by construction, not validation.
- Recommendation: versioned validation manifest/report in audit mode, typed historical/positive-only/human sources, impossible-threshold preflight and separate drift/seed recall/label severity. Do not relax existing gate, use candidate as reference or expand anchors circularly. No more human rounds; independent population precision remains unknown.
- Verification: prior gate exactly reproduced, independent arithmetic,6byte-identical replay files,4,707protected files intact, process/network/DB forbidden. Ruff940tests+363subtests. Source CSVs local; publish aggregates/script. Code behavior/scores/anchors/thresholds unchanged.


## 2026-11-02 — versioned validation contract, audit-only

- User scope: TDD implementation, existing data, preserve human scores and upload block, zero LLM/DB, update plan/PR86. Reused approved CSV seams; no agents/models.
- Added rarity-validation-audit-v1 public manifest→CSV/JSON audit. Strict role/unit/date/hash/universe metadata; exact ID/POS mapping, complete consistent candidates, contradictory human labels fail closed. Atomic output/no overwrite; historical drift, positive-only seed recall and human150/50 metrics separated. Declared fit/override/none/unknown interpretation; no global PASS or upload authority, including perfect metrics.
- RED→GREEN7tests and18negative subcases: missing module, human metrics, incompatible manifest, identity/POS/references, provenance/reuse warnings, empty L1 and CSV/replay. Preserve existing gate code; no framework/transport/upload integration.
- Full inventory77,698IDs/75,147forms,200human/74,947unknown. Reproduced baseline fitted10/150 and13/50severe; conservative0through override only. Baseline L1precision38/45=.8444 on labelled development subset, coverage45/870=.05172; conservative51/51with51/876coverage. Both leave825L1forms without human reference. Review50has no L1; undefined metrics null.
- Actual Step4+actual gate blocked both baseline and candidate before forbidden WordStore/marker boundaries; no external side effects. Existing thresholds and every original score unchanged.
- Validation: Ruff947tests+381subtests PASS;400human comparisons independently reconciled,7byte-identical artifacts,4,718protected inputs intact. Local build/d1/validation-contract-2026-11-02; publish code/tests/contract/aggregates only.
- Next suggested step: read-only fresh snapshot and migration dry-run plan for identity/differences, never automatic ID shifting, upload or quality certification. Explicit future acceptance policy still needed; no new user annotations or silent relaxation of gates.


## 2026-11-02 — fresh snapshot and conservative migration dry-run

- User accepted read-only snapshot/dry-run. Used Supabase skill/plugin: project discovery, count/ID SELECT, then full single-SELECT aggregate captured2026-11-02T20:32:03.276616Z.77,698rows, IDs233095..310792; no DML/DDL or DB writes. Do not claim plugin session read_only setting. No LLM/subagents.
- Initial parsing of the MCP untrusted-data wrapper matched its explanatory inline tag; fixed delimiter parsing before persistence, no repeated SQL. Original complete snapshot JSON2,084,739bytes/count verified and kept local; no credentials in artifacts.
- TDD exact-form/POS migration mapper: ignore old/reused IDs; unique73,308rows and4,390score-equivalent duplicates across2,165groups. Equal cardinalities required; missing/POS/count conflicts quarantined. All77,698mapped, zero issues. Observed+155,396on unique pairs is diagnostic only, not automatic offset.
- Full candidate would change50,889rows, preserve26,809;6,664gaps>=2.30,540transitions5->4; no evidence that historical disagreement means error. Human priority233rows,165changes/144forms,61large differences/54forms; original200references intact. Other50,724changes provisional baseline.
- Reprojected immutable scores/references into live-ID audit universe with explicit group provenance. Actual Step4+gate blocked before forbidden DB/marker boundaries: Jaccard.146784 vs.7 (ceiling now.793187), seed membership.082192/recall.5625 vs.8/.8. No SQL updates or authorization.
- Verification: Ruff951tests+386subtests;4new tests+5subcases, each live row independently reconciled,13byte-identical replay artifacts,4,729protected files intact. Local build/d1/migration-dry-run-2026-11-02. Code/aggregate report/plan to PR86; row-level snapshot stays local.
- Recommendation: no full migration; next prepare165human corrections with optimistic identity/current-score preconditions and rollback CSV, acceptance policy explicit before any upload. No further annotations or LLM experiments.


## 2026-11-02 — human-only165 correction package and guarded rollback

- User requested TDD preparation only, preconditions/rollback CSV, no upload/LLM/DB; update plan/PR86. Reused approved CSV seam, no agents.
- Public prepare_human_corrections validates pinned exports, replays full migration plan and reconciles projected references with original human working_level rows. Extracts only changed human rows; fails resealed plan/reference omissions or fabricated levels. Atomic package/no overwrite.
-165corrections/144forms,165inverse rows,233guards/200forms including68already-correct rows;61large differences. Guard verifier checks literal ID/word/POS, before/after level and full reviewed-form membership. Unreviewed rows outside guard scope; full-inventory legacy gate separate.
- Offline application to copies changes exactly165, leaves77,533others unchanged; inverse reconstructs original snapshot bytes. Postcondition match never claims freshness/execution/rollback permission. Future rollback needs confirmed apply receipt and conflict checks; CAS values alone cannot detect ABA. No executor/SQL/update path added.
- Existing gate on full simulated inventory: Jaccard.964595PASS, seed membership.047702FAIL, recall.429688FAIL.55seed hits versus54before; original uploader/gate/thresholds unchanged, upload entrypoint not invoked.
- TDD RED→GREEN extraction, lineage validation and stale-state checks;5new tests+10subcases; totalRuff956tests+396subtests PASS.165IDs independently reconciled,200references unchanged,16byte-identical replay files,4,754protected originals intact. Zero DBreads/writes/model calls. Uses captured2026-11-02T20:32:03.276616Z snapshot, no new freshness claim.
- Local build/d1/human-corrections-2026-11-02; publish policy/code/tests/aggregates only. Next explicit acceptance policy for human-only corrections, separate from executor/promotion; no implicit bypass of legacy seed gates or new user ratings.


## 2026-11-03 — Human correction acceptance policy, audit only

- Implemented versioned CSV audit for the frozen165 correction package; replay original
  plan/human sources, pin exact scope and snapshot, compare full candidate, inverse and
  Jaccard≥.7. Legacy seed gate computed separately and unchanged; no upload authority.
- TDD7tests/26subcases; RED→GREEN for resealed package mutations, strict schema/source
  binding, ambiguous score fields, out-of-scope candidate diagnostics and inverse check.
  Full Ruff+963tests/422subtests PASS. No subagents/models, DB reads/writes or uploader.
- Actual165/233/200 pass all6criteria;77,533rows untouched, inverse restores snapshot.
  Legacy96.459%/4.770%/42.969% still FAIL. Zero direct human–seed contradictions;
  incompleteness/global seed placement causes failure, not a contradictory reviewed label.
-4,778protected files intact;10byte-identical audit replay files; original200scores retained.
- Plan stage12 and PR updated. Next: explicit operational policy promotion/integration,
  then live transactional guards/receipt/rollback; no additional annotation or calibration.


## 2026-11-03 — Approved human flow implementation, no DB/LLM

- User explicitly approved scoped human policy; separate default-offline CLI +
  transaction adapter. Jaccard original/current mandatory; anchors diagnostic;
  Step4/WordStore/Step5 unchanged. Approval pins policy/package, execution needs
  additional explicit package confirmation and dedicated DSN.
- TDD13tests/27subcases: approval, full live guards, partial failure/receipt/commit,
  trigger side effects, lost acknowledgement/recovery, inverse/ABA/xid age, source
  mutation and psycopg parameter/transaction contract.976tests+449subtests/Ruff PASS.
- Actual165-package preview/rehearsal with memory store only: exact candidate,
  233guards/200references,77,533untouched, retry without reapply, rollback restores
  values.4,791files intact,14byte-identical preview files. Zero DB/DDL/models.
- Durable ledger schema prepared, NOT installed. Server concurrency/RLS/trigger/
  xmin/durability semantics not integration-tested. Next isolated PostgreSQL tests,
  then separately authorized deployment/application; policy approval already given.
- Validated design lesson: a lost commit acknowledgement cannot be classified as
  rollback. Persist receipt in the same transaction; recover before repeating DML.


## 2026-11-03 — Disposable PostgreSQL integration and receipt-trigger fix

- Approved next step: real PostgreSQL17.9 in an owned Docker container/temporary
  volume, loopback only,512MiB, exact image digest. No project DSN/model calls.
- TDD integration exposed two ledger-trigger failures: unexpected words mutation
  and receipt rewrite after first post-check. RED observed on real PostgreSQL;
  final inventory/receipt checks and immediate constraints make both GREEN.
  Rollback covered too; added offline regression3subcases.
-17integration cases PASS: real locks/concurrency/one-time duplicate apply, schema,
  RLS/privileges, deferred/receipt failures, backend termination, restart, real xmin
  ABA detection, recovery after injected post-commit lost ACK, full165package.
- Full77,698-row snapshot in test DB: exact165changes,77,533untouched, retry does not
  reapply; rollback restores all original values.4,885protected files unchanged.
- Normal Ruff+977tests/452subtests PASS;17server tests skipped by default and run
  separately. New reusable opt-in script; container+volume cleaned,104MiB image cache.
- Harness surprise: Docker's automatically published port did not survive restart
  access as expected; reserve an explicit loopback port for the owned lifecycle.
- Next: production read-only preflight, then separately instructed ledger deployment
  and apply. No production schema/data touched; no power-loss durability claim.


## 2026-11-03 — Real read-only preflight: OrioleDB compatibility blocker

- Authorized metadata/data reads only, plan/PR update. Supabase skill consulted;
  five SQL attempts inside BEGIN READ ONLY, four successful and one xmin failure.
  No DDL/DML, table locks, installation, model/subagent calls, or apply/rollback.
- Surprise: project engine17-oriole, extensionOrioleDB1.8, words/default access
  methodorioledb. PostgreSQL17.9 matches the isolated server but xmin SELECT raises
  XX000. Current heap adapter cannot run here; removing version checks is unsafe.
- Inspected roles/memberships/grants, RLS/policies, columns/constraints/indexes,
  DML triggers/rules, DDL event triggers and default ACLs. Words RLS on, postgres
  BYPASSRLS; no words triggers/rules. Private ledger absent; no dedicated executor.
- Full77,698-row canonical ID/word/POS/score SHA-256 equals pinned original.
  Direct233-row capture matches all guards:165pending corrections,68already correct,
  200references. Offline provenance/preview PASS; projected Jaccard96.459%; unchanged
  legacy seed diagnostic4.770%/42.969%. No claim about other columns or prior ABA.
-26focused tests +66subtests PASS.7replay outputs byte-identical after JSON key-order
  normalization;6,117protected files intact;33local artifact hashes verified.
  Raw233-row data stays local; aggregate report and read-only catalog queries in PR.
- Next revised: TDD capability guard and explicit row revision on isolated OrioleDB,
  covering all writers, ABA/delete-reinsert, receipt and rollback. Only then prepare
  separately authorized schema/role deployment/application. Policy remains approved.


## 2026-11-03 — TDD explicit row revisions on isolated OrioleDB

- User approved the proposed OrioleDB adaptation/tests. Reused confirmed CSV flow
  and transactional adapter seams; TDD/codebase-design skills, no model/subagents.
- Owned Supabase17.9.0.029-orioledb image pinned by digest, extension1.8 asserted,
 512MiB/1CPU/loopback/new volume. Reproduced actual xmin failure. Initial libc locale
  failed Oriole table creation; minimal fixture uses C/UTF-8. No production access.
- RED→GREEN: unsupported capability, apply/rollback on Oriole, cross-installation
  receipt, broken/competing revision triggers, ledger-trigger epoch change.
  Added DB-issued sequence token on every INSERT/UPDATE, installation UUID and
  early/repeated catalog verification. Heap keeps xmin; no public interface growth.
- Non-owner external writers cannot reuse supplied tokens/reset sequence/disable
  trigger. Same-score, ABA, delete/reinsert, concurrency, restart, role/RLS, deferred
  failures, receipts, disconnect/recovery and rollback exercised on real OrioleDB.
- Surprise: SHARE lock on contract required extra write rights; changed to ACCESS
  SHARE and kept executor SELECT-only. Recheck epoch at final snapshot before commit.
-28/28 Oriole tests PASS with full165 package/77,698 rows;17 heap tests PASS,11Oriole
  cases skip.980offline tests +456subtests and Ruff PASS;28integrations opt-in.
  Apply candidate exact;77,533scores unchanged; retry/rollback correct.6,151protected
  files unchanged per full run. Both container/volume inventories empty afterward.
- Deployment SQL is prepared/tested locally only. Bootstrap assigns tokens to all
  rows without changing scores; separate structural installation, not apply165.
  Dedicated role/grants and production writer compatibility still need preparation.
  No DB installation/application or LLM calls; no claim against owner tampering,
  divergent restore or physical power failure. Policy and original labels unchanged.


## 2026-11-03 — TDD offline production installation bundle

- Prepared only; no DB/network model calls, installation, container execution or score
  changes. Reused approved CSV/package seam, TDD/codebase-design guidance.
- RED→GREEN: missing generator, unlisted SQL accepted, incomplete check contract,
  final data check absent after installation-receipt write.6 public-interface tests.
- Hash-bound preflight capture and original snapshot; one atomic ledger/revisions/
  NOLOGIN role/grants proposal;17 prechecks/16 postchecks, full existing-column hash,
  installation receipt, unchanged CSVs, integrity manifest and operational runbook.
- PostgreSQL17 creator ADMIN membership accounted for; no inherited/SET membership,
  credentials or login activation. NOLOGIN is preparation, not apply authorization.
- Surprise: local LoadDictionary.kt uses named INSERT columns but TRUNCATE/reload;
  IDs/membership may change despite restored scores. Requires reconciliation; local
  source audit cannot certify all deployed writers. Writer source/hash recorded.
-986tests +456subtests PASS, Ruff PASS;28server integrations skipped.9 main bundle
  files replay identically;6,151original files unchanged. ZIP/hash retained locally.
- Assembled SQL NOT parsed/executed on PostgreSQL this turn. Earlier28Oriole/17heap
  component tests are not new full-bundle runtime evidence. Next: isolated complete
  package rehearsal, then separately instructed production installation/application.


## 2026-11-04 — complete installation rehearsal on owned OrioleDB

- User authorized isolated installation/fault recovery, not production writes.
  Reused TDD skill and agreed package/SQL/transaction seams; no model/subagents.
- Added12 opt-in integration cases and --installation-bundle to existing harness.
  Original immutable bundle ran unmodified with all9 captured hooks and77,698rows;
 17/17 prechecks and16/16 postchecks PASS, including after restart.
- Faults: DDL rejection, non-score column mutation, terminated backend, inventory
  drift, exclusive-lock timeout; all atomic/retryable. Post-commit ACK simulated,
  receipt retained, duplicate installation refused. Postflight rejects later grants,
  disabled revision trigger and non-score edits despite unchanged score projection.
- Complete fixture install grants allow165 apply/retry/rollback:77,533scores preserved,
  rollback original projection exact. Full unrelated-column fixture data preserved.
- Surprise/RED: captured event-trigger owner cannot be assigned to non-superuser.
  Corrected fixture bootstrap with temporary SUPERUSER, removed before installation.
  Runtime/SQL passed; no product fix needed, no invented RED→GREEN claim.
-12/12 server tests PASS24.23s;986offline +456subtests PASS,40server cases skip by
  default. Ruff PASS.6,175protected files unchanged, original bundle/hash preserved.
  Container/volume removed; cached image, no pull. Production DB not accessed.
- Fixture contains real4-column projection plus synthetic extra column, not full
  production backup. Captured hook bodies run locally; hosted service behavior not
  certified. Next fresh real read-only preflight + separately instructed installation;
  NOLOGIN default, activation/apply remain separate. Policy/labels/gates untouched.


## 2026-11-04 — refreshed real installation preflight, read-only

- Supabase skill; verified project pdliedweugywbiczajxn ACTIVE_HEALTHY. Exactly2 SQL
  transactions BEGIN READ ONLY/ROLLBACK, session/current_user postgres. No DDL/DML,
  explicit table locks, sequence advancement, model calls, secret reads or direct DSN.
- Original17 installation predicates all PASS at00:49:33 Europe/Bucharest; second
  capture00:50:38 confirms77,698 projection hash and233 individual guards.165pending,
 68already correct. RLS/grants/9DDL hooks unchanged; private schema/executor absent.
- No other words locks visible at second capture; no future lock reservation. MCP
  connection verified only; HUMAN_CORRECTIONS_DSN absent. PostgREST exposed-schema
  setting not visible, so no claim about all hosted API settings.
- Replayed provenance/policy offline with psycopg connect prohibited.35focused tests
  +70subtests PASS;6replay outputs byte-identical;7,124protected files unchanged.
  Raw rows/SQL/captures local, aggregates published. No runtime/pinned SQL changes.
- Local evidence parsing initially matched the tool warning envelope; fixed to the
  newline-delimited data block without repeating SQL. Replay comparison corrected
  expected filename report.json to actual result.json; both were local tooling only.
- Result: installation prerequisites satisfied now; next separately instructed
  structural installation with repeated checks/lock, NOLOGIN/postflight. Activation
  and apply165 remain separate. Existing approval/labels and automatic gates intact.


## 2026-11-04 — authorized production structural installation

- User “do it” follows recommendation for structural installation; scope announced:
  ledger/revisions/NOLOGIN role only, no apply165 or executor activation. No new
  permission question, no LLM/subagents. Exact immutable bundle hash verified.
- Real project ACTIVE_HEALTHY; repeated original17prechecks PASS. Executed original
 02-install.sql once via Supabase MCP, one transaction with exclusive lock, repeated
  checks and full existing-column preservation hash. No SQL patch/retry needed.
-16/16 postchecks PASS in separate read-only transaction. Durable receipt read in
  another: timestamp07:10:27UTC (09:10:27local), epoch f7256150-4123-4170-88b0-41c8a5e5b387.
 77,698unique revisions1..77,698; before/after full-column hash6d1052a2...90f8a3 equal.
- Executor NOLOGIN, no password provisioned; only postgres ADMIN membership with
  INHERIT/SET false. API-role private USAGE false; correction ledger0. No scores
  changed;165pending. Original policy, labels, gates and runtime/SQL unchanged.
- Advisor0private findings;5existing public objects visible to anon GraphQL,
  documented with remediation link; no out-of-scope ACL changes.7,155original files
  unchanged. One write transaction plus3read-only; raw receipt/captures/manifest local.
- Tests not rerun without code change; actual postflight/receipt verifies deployment.
  Next dedicated-connection configuration/controlled activation, initially read-only;
  separately instructed apply165 remains outstanding. No automatic reinstall/uninstall.


## 2026-11-04 — dedicated connection setup and read-only verification

- User approved connection setup/controlled activation. No human corrections, new
  grants or LLM calls. Read installed contract and local config without exposing secrets.
- Direct endpoint DNS unavailable. Existing config used JDBC URL and separate user/
  password; corrected local parser without executing the env file or installing dotenv.
  Public CA bundle rejected the service chain. Located CA URL in official Supabase
  Studio source; downloaded scoped CA and retained TLS verify-full.
- Surprise: pooler startup options did not enforce read-only; initial SELECT probe
  observed off. All validation transactions explicitly BEGIN READ ONLY and verify on.
- Existing libpq generated SCRAM verifier from locally random secret. Protected
  service/passfile written first, ignored by root checkout; role password/LOGIN changed
  in one transaction. No passwords/verifiers in model output, process arguments,
  evidence or repository. Directory0700/files0600; original admin config untouched.
- Dedicated authentication, role flags/grants, runtime revision contract and whole
  snapshot verified.233guards PASS;165pending/68correct; ledger0; original projection
  unchanged. Original installer NOLOGIN check false by design, other15PASS.
- Local reusable read-only verifier/runbook; standard service/env interface.7,172
  protected files unchanged. No runtime/SQL changes or redundant suite rerun.
- Published aggregate results only; private endpoints/credentials omitted. Next
  separately instructed apply165 with transactional revalidation and receipt.


## 2026-11-04 — approved human corrections applied in production

- User confirmed the proposed apply step. Reused existing dedicated connection and
  immutable policy/package; no new permissions, schema changes or LLM calls.
- Fresh read-only preflight233/233 and offline provenance/acceptance preview PASS.
  Captured full inventory and hash of every other column before execution.
- Existing CLI applied165 sequential CAS updates in one transaction, with live
  guards/quality checks and durable receipt. Commit acknowledged; no retries.
- Separate READ ONLY connection recaptured all77,698rows:165score/revision changes,
 77,533fully unchanged;233postconditions pass. Other-column digest unchanged;
  receipt and post-versions match the committed local evidence.7,187protected
  files unchanged. No rollback performed, original rollback CSV retained.
- Jaccard96.459% against original/live reference. Automatic legacy anchor gate
  remains FAIL; scoped approved human policy passes. No baseline-only uploads.
- Runtime unchanged; no redundant suite rerun. Published aggregate outcome only,
  detailed receipt/snapshots/connection remain local. Updated plan/handover/ADR.
- Next review/merge stacked PR85/86. Human deployment complete; broader automatic
  promotion remains a separate semantic-validation decision, no new user ratings.


## 2026-11-04 — PR85/86 offline review and merge preparation

- Surprise: GitHub85 was already merged on October30 into82's branch, although
  earlier handovers recommended merging85/86.81/82 still open; do not infer main
  integration from merged=true. Parent tree equals85 head;86 delta unchanged.
- Reviewed standards/spec separately without subagents/model calls. No remaining
  code blockers found; corrected stale initial deployment status in ADR/report.
- Ran official offline checks on both exact heads with DB/network/process guards:
 85:883tests+220subtests;86:986tests+456subtests,40DB integration skips; Ruff PASS.
  CI green on original heads; no review threads/negative reviews. No DB access,
  score changes, LLM calls or dependency installation.
- Recommended86 retarget to85's merged parent;81/82 outside current merge scope
  unless user explicitly expands it. Review report records limits and exact refs.


## 2026-11-04 — final main integration

- User authorized final PR from d1-evaluation-adapter to main and merge after checks.
  81 merged first;82 subsequently merged into81's old branch, so main lacked82/85/86.
- Separate worktree; merged main36723fe into stack594e168 cleanly. Runtime/tests/
  scripts match previously reviewed6a8f7bf. Reviewed initial82 exact-form delta too.
- Integration surprise: uv.lock omitted evaluation/frequency extras. Reproduced
  uv lock --check failure; regenerated lock without upgrading existing main pins;
  offline lock check PASS. Only package metadata fetched; no project installation.
- Official guarded offline suite PASS:986tests+456subtests,40DB tests skipped;
  Ruff PASS. Local tests use existing environment, not newly installed lock versions.
- Plan/report updated; final head must pass CI before SHA-pinned merge. No DB,
  LLM calls, score operations, model loading, branch deletion or unrelated cleanup.

## 2026-11-05 — offline automatic promotion simulation

Froze policy and historical input hashes before route scoring. Group-held-out
pilot and frozen risk50 scores yield severe errors 9/101 and 1/5 for wordfreq,
2/49 and 12/45 for fallback. All 12 risk50 fallback misses are human2 versus
automatic4. Both routes held. Post-human snapshot simulation splits 50,724
changes into 7,537 observed and 43,187 fallback. All 233 human IDs protected.
Independent counts and two-run replay reconciled. No DB, inference or new ratings.

## 2026-11-05 — paired bounded fallback simulation

Reused the frozen pre-override evaluations from PR89. The missing-frequency rule
kept the historical score on two pilot forms and four risk forms. Pilot lost one
useful true-4 and one true-5 correction with zero severe errors avoided. Risk50
avoided three severe errors, lost zero, and tied on one intervention. Reconstructed
200 decisions from the original hashes and reconciled 18 slices. Recommend holding
both routes. Zero new ratings, inference or database access.

## 2026-11-06 — Automatic promotion package, audit only

Prepared the frozen conservative candidate as disjoint wordfreq/fallback deltas
and inverse CSVs. Reused exact-form/POS migration mapping and existing quality
checks. TDD at the authorized CSV→audit-package boundary, including tampered/resealed
sources, human POS protection, approval-mode rejection, incomplete mapping and replay.
992 tests +468 subtests passed,40 DB integrations skipped; Ruff passed. Fifteen
artifacts match on replay. Independent stdlib reconciliation checked all77,698 rows,
233 protected rows and50,724 proposed changes; in-memory application/inversion restores
the archived snapshot. Candidate bytes match the earlier both.csv. Six source hashes
unchanged. No new labels, model calls, network collection or DB access.

Documented a concrete provisional-risk policy proposal and its unresolved decision:
legacy gates still fail and remain enforced. No approval/threshold/executor change.
Rollback CSVs explicitly require future committed receipts/post-write revisions,
not archived revisions. Next after policy approval: separate automatic contract/flow,
isolated rehearsal, then separately authorized live preflight/application. PR89 updated
with aggregate artifacts only; full snapshot-derived row data remain local.

Review caught competing snapshot score columns changing legacy audit semantics.
Added a failing regression, then rejected final_level/median_level in snapshots.
Rebuilt/replayed the final package; candidate bytes unchanged. Existing lesson reused.

## 2026-11-07 — Accepted automatic policy, transactional flow and isolated rehearsal

User accepted the documented provisional-risk policy and requested implementation/
isolated rehearsal. Recorded acceptance for the exact frozen candidate, package and
both routes. Separate automatic ledger/adapter/CSV flow; human flow and legacy gates
unchanged. Metrics remain calculated with actual FAIL outcomes, diagnostic only in
the accepted hash-bound scope. Default preview has no DSN lookup or store access.

TDD exposed missing manifest coverage and a concurrent acceptance-read hash race;
fixed both. Whole-row fingerprints catch trigger changes outside score/revision.
Initial per-row SQL made50,724network round trips. Added a failing real-server
statement-budget regression, replaced with one parameterized multi-row CAS UPDATE;
partial matches still roll back entirely. No parallel model or update calls.

Final:1,003offline tests+479subtests PASS,58opt-in integration skips; Ruff PASS.
18/18owned PostgreSQL17.9/OrioleDB1.8 tests PASS, including dedicated role/RLS,
trigger/deferred/ledger faults, timeout, backend termination, lost apply/rollback
ACKs, concurrent retries, revision conflicts and full inventory.50,724changes,
233protected rows, exact restoration of scores and other columns. Full apply6.75s,
rollback6.64s locally including validation, not a production lock-time estimate.
Seven sources and1,135server artifacts hash-verified. No real DB access, new human
ratings or LLM calls. The absent pinned image was fetched; container/volume removed.

Next: live read-only preflight, then prepare minimal automatic-ledger/role deployment
against that environment. Live installation/application not authorized by this stage.
Policy already accepted; avoid repeating approval or requesting more labels. PR89
updated with aggregate results; credentials and row-level test artifacts stay local.

## 2026-11-07 — Automatic promotion production preflight, read-only

Authorized continuation: production reads only. Five bounded REPEATABLE READ READ
ONLY transactions through Supabase MCP, all read_only=on; no DDL/DML, installation,
LLM, new labels or model loads. 21/21 capture checks passed:77,698 identity/POS/score/
revision rows match approved post-human snapshot;233protected rows and entire165
human correction receipt unchanged. Runtime revision contract/epoch valid;9DDL
hooks unchanged;APIroles lack private USAGE;no applicable default grants. Automatic
ledger/role absent, as expected. Runtime not ready until separate installation.
Aggregate report/plan updated;raw captures,SQL,independent digest comparison and
replay script retained locally. No runtime changes;previous1003tests+479subtests
and18OrioleDBintegrations remain applicable. Next:TDD versioned installer/grants,
isolated rehearsal,then separately authorized installation and application.

## 2026-11-07 — Automatic installation package, TDD and exact OrioleDB rehearsal

Implemented offline acceptance/package/capture → versioned SQL bundle;28prechecks,
39postchecks,NOLOGIN role,explicit grants,private automatic ledger/installation receipt.
Reused exact runtime revision SQL as a shared constant;human runtime behavior unchanged.
RED/GREEN caught nontransactional sequence reset and missing lock on existing human
installation receipt. Added checks/lock and recovery guidance. Fixture-only fix: do
not regenerate a human bundle when the test explicitly uses the immutable original.

1008offline tests+479subtests PASS,78server integrations skipped by default;Ruff PASS.
20isolated OrioleDB cases PASS including exact package with9captured DDL hooks and
all77,698rows;new executor apply50,724/retry/rollback preserved233human rows and receipt.
24bundle artifacts identical at replay;9input pins unchanged;owned server/volume removed.
One additional explicitly READ ONLY production capture for complete deployment pins;
no real DDL/DML,models/LLM or new labels. Raw deployment captures/individual receipts
remain local. Local standards/spec review;no external model delegation.
Next:separately authorized real structural installation with disabled executor,then
activation/connection verification and separately authorized score application.

## 2026-11-07 — Authorized production structural installation, executor disabled

User approved the previously recommended real structural installation only. Verified
frozen bundle/installer hashes and all inputs;28/28live read-only prechecks PASS.
Executed the exact tested SQL once via Supabase apply_migration;success and migration
history confirmed.39/39independent postchecks PASS after commit;separate read-only
receipt/role/ledger verification.77,698rows/all columns/scores/revisions and233human
rows preserved;human receipts/grants,epoch andsequence unchanged. Automatic ledger
empty;executor NOLOGIN with bounded grants. No login/password activation,score apply,
model calls or new labels. Security advisor returned same5existing findings,no new.
Saved raw evidence locally;offline verifier reproduces aggregate report. Plan/PR
updated. No runtime changes;previous1008tests+479subtests and20integrations retained.
Next:separately authorized dedicated executor activation/connection check/dry-run,
then separately authorized score application and postcheck/rollback receipt.

## 2026-11-07 — Automatic executor activation and dedicated connection verification

Explicit user authorization:activate executor/check dedicated connection,no scores/LLM.
39installation postchecks passed before activation. New independent random password,
libpq SCRAM verifier;changed only automatic role LOGIN/password. Dedicated service/
passfile0700/0600,TLS verify-full;human files hash-unchanged. First connection rejected
ConfigParser spaced delimiters locally;fixed key=value,second authenticated. Explicit
REPEATABLE READ READ ONLY:correct session identity,9privilege checks,77,698rows/full
column digest,233guards,revision epoch and empty ledger all PASS. Administrative
postflight:38PASS,expected NOLOGIN-only failure. Offline accepted-package dry-run:
50,724planned,zero applied. Temporary activation SQL removed;raw evidence local.
No runtime changes/no redundant suite rerun. Plan/PR updated. Next:separately authorized
frozen-package apply with locked preconditions,postcheck and atomic rollback receipt.

## 2026-11-07 — Authorized automatic production apply and independent verification

User approved frozen50,724-score apply. Verified implementation against full OrioleDB
rehearsal hashes,package/candidate pins,dedicated READ ONLY inventory/guards/privileges,
and38applicable administrative checks. Existing automatic runtime applied7537wordfreq
+43187fallback changes in one transaction with exact CAS IDs/count and final receipt/
whole-inventory validation. Independent READ ONLY postcommit connection confirmed
all77,698candidate rows,50,724new versions and committed receipt;26,974unchanged rows,
including233human rows,all non-score columns unchanged. Human receipts/grants,epoch,
RLS/hooks preserved. Four historical pre-application checks now intentionally fail;
new-state postcheck passes.32protected input/config pins unchanged. Exported50,724
rollback preconditions with committed revisions;inverse projection restores before
scores offline only. No LLM,new evaluations or rollback. Raw artifacts local;aggregate
report/plan/PR updated. Operational objective complete;review/merge and retain recovery
artifacts. Population accuracy/fallback4vs5 limitations remain explicitly accepted.

## 2026-11-07 — PR89 pre-merge review

Reviewed fixed diff4cfc166..9e963ca against AGENTS/lessons and the automatic-flow/
installation ADRs, accepted policy and plan. Standards:0actionable findings.
Spec:0actionable findings. Checked human protection, package/source pins, exact CAS
IDs, receipt/revision checks, retry/rollback behavior, installation privilege scope
and preserved legacy quality gates. Local two-axis review;no model delegation.
Fresh sanitized offline check:1008passed,479subtests passed,78integration skips;
DB/network blocked. Existing OrioleDB evidence verified offline:18flow tests and
20installation tests;1135+1076artifact hashes checked. Old flow evidence predates
the human-adapter SQL constant extraction;AST equivalence verified. Latest
installation evidence matches current implementation hashes. No DB tests rerun,
DB access/changes or LLM calls. CI green on9e963ca;no unresolved review threads.
Review artifacts:build/d1/pr89-review-2026-11-07 (local). Merge conditional on green
CI for this log-only commit and unchanged reviewed runtime. Quality limitations
remain:accepted legacy gate failures and unproven population/fallback4vs5 accuracy.

## 2026-11-07 — D1 Score v2 implemented, run, rejected

- User authorized implementation + inference + analysis; isolated branch
  `codex/d1-score-prompt-v2`, latest origin/main; main checkout untouched.
- TDD: explicit Score mode with frozen native question/legend and historic lower
  median; shared lexical validator; sequential CSV collector; durable failure
  stop and retry archive. Post-run regression: existing failed receipt blocks
  implicit resume before any new call. Choice behavior preserved.
- Surprise: historical150 evidence has two incomplete contexts. Initial attempt
  stopped before inference; retained archived attempt. Explicit historical-only
  opt-in preserves inputs; corrected/default validation remains strict.
- Offline replay1,000/1,000 identical; corrected evidence1,150 validated. Frozen
  A/B/C/D experiment800/800 sequential Score calls; no labels in requests, no DB;
  generator idle, authorized Splash unload, RAM minimum14.57GiB, D1 unloaded.
- Final audit: exact requested factorial matrix, source/config hashes, full
  cohorts150/50, no overlapping calls, receipts800 replayed,8 protected files
  unchanged. Raw artifacts `build/d1/score-v2-2026-11-07`; executed source archived.
- Severe errors150/50: baseline11/13, A43/7, B59/6, C64/6, D72/6. D predicts3
  for147/150 and misses true5 by≥2 in21/22 and5/6. All candidate gates fail.
  Keep human overrides/baseline; stop v2 branch, no1,000 expansion or decoder tuning.
- Comparison TDD rejects malformed/failing/missing and consistently truncated
  cohorts; checks frozen inventory. Full `scripts/check.py`:1010 passed,
  40 skipped,456 subtests; Ruff/diff checks pass. Planner review findings resolved.
- Plan/research/aggregate receipts saved. Next: review/PR of reusable tooling
  and negative result, not activation of v2. No new user evaluations.

## 2026-11-08 — V3 offline calibration and combination

- User authorized TDD + offline calibration150/50, no inference/new labels/DB.
  Isolated branch `codex/d1-score-v3-offline`, derived from verified v2 commit.
- Fixed native A before fitting. Nonnegative affine least squares for D1 expected
  level, baseline-only ablation and baseline+D1. No search or post-result tuning.
- Important leakage fix by design: refit wordfreq thresholds in each outertrain;
  historical OOF rows are descriptive only, never meta-model covariates. Five frozen
  folds142groups, full150fit→50. Meta-training baseline features in-sample outertrain.
- CSV public seam TDD15tests: known scales/ties, independent signals, negative/
  constant/collinear predictors, input/family validation, label-isolation and gates.
- Results severe150/50: refitbaseline11/13, native43/7, calibrated34/5,
  baselinecal11/13, combined11/13. D1alone avoids7/9 but introduces30/1 versusbase.
  Combined changes only război1→2 and aurolac4→5, no severe correction; all gates fail.
- True5: calibrated12/22 and2/6 versusbase3/22 and1/6. Missingwordfreq performance
  differs sharply by selection: pilot13/49 versusbase2/49, challenge4/45 versusbase12/45.
  Do not infer a general missing-frequency routing policy from the challenge set.
- Audit:200forms,210sourcefiles unchanged; six label-mutation checks on temporary
  copies;18 independent installed-SciPy NNLS checks; portable pack replay identical.
  Network, subprocess and DB blocked during evaluation/audit; original labels intact.
- Final `scripts/check.py`:1025passed,40skipped,456subtests; Ruff/diff checks pass.
  Planner read-only review: no blockers. Source snapshots/protocol retained; formatting
  after first execution verified by byte-identical predictions/fits/report replay.
- Plan/research updated; keep baseline/human priority, no v3 expansion or promotion.
  Next review/PR of reusable evaluator and negative result. No push/PR this iteration.

## 2026-11-08 — Publish v2/v3 evaluation as PR90

- Explicit user request: push `codex/d1-score-v3-offline` and create PR with
  implementation, tests, v2/v3 results and plan; no LLM or DB actions.
- Published commits5cd2632/a242d42; created
  https://github.com/fabian20ro/rarity-classificator/pull/90 targeting main.
- GitHub revealed stale origin/main: the clone's fetch refspec tracks only
  codex/d1-evaluation-adapter. `git fetch origin main` updated FETCH_HEAD, not
  origin/main. Fetched explicit main tracking ref and integrated4e1a60e.
- Merge conflicts only in append-only ITERATION_LOG/LESSONS_LEARNED. Verified
  both sides preserve the base prefix, retained all additions from both histories.
  No source-level conflict or inference/DB action.
- Post-integration `scripts/check.py` with audit-hook DB/network blocking:
  1047passed,78skipped,479subtests; Ruff PASS. Historical CSV bytes/hashes preserved.
- PR includes negative v2/v3 conclusions; no automatic-score promotion.
  Plan updated with PR link; review/merge remains separate from publication.

## 2026-11-08 — D1 relative temperature, offline150/50

User: TDD single-temperature calibration on existing distributions, no LLM/new
labels/DB. Reused agreed CSV seam and public v3 validation/comparator evaluator.
Predeclared beta[.05,20],epsilon1e-12,NLL,lower median; no post-outcome tuning.
Red→green: missing evaluator / analytic T=.5; uniform identity/report failure
then implementation. Boundary test corrected float expectation: near-one
probability may round to1; no artificial clipping introduced. Twelve new tests.
1059passed,78skipped,479subtests; Ruff PASS under offline guard. Independent
SciPy6fits,6 real label-isolation mutations in temporary copies, identical replay,
unchanged v3 outputs and210 original source hashes. Planner/read-only review PASS.
Results150/50:baseline11/13,D1native43/7,v3affine34/5,temperature32/7 severe;
excess41/9,Tfull=.396120. Surprise: true1 gain masks true4 regression2→8;
50 exact-level5 precision0/3 and otel human5→prediction1. User informed.
Gate FAIL; preserve all scores and promotion blocking. Report/plan and portable
artifacts saved. Suggested separate regularized class-bias experiment with inner
CV150 only; not implemented. No model loading, calls, DB or new evaluations.
No push or PR update requested in this iteration.

## 2026-11-08 — Regularized class biases, nested offline150/50

User: implement TDD regularized class corrections; tune only150, analyze severe
errors and true1/4/5; no LLM/new labels/DB. Public CSV seam already agreed.
Fixed q=softmax(log(p)+b), zero-sum bias, temperature1; mean NLL+lambda/2||b||²;
grid.01/.1/1/10+identity, pooled inner CV and strongest-first ties. Outer five
historical folds, inner remaining folds, full150-selection for50. No post-hoc tuning.
TDD red→green: missing evaluator/known ranking correction; missing report/identity
metrics. Ten tests include analytic bias solution, nested isolation, numerical
edge cases and fail-closed input/output. No added runtime dependencies.
1069passed,78skipped,479subtests; Ruff PASS under offline guard. Independent
SciPy audit104regularized fits, all inner selections/IDs/pooled losses,6 real
label-mutation checks on temporary copies, replay, metrics/gates,210 original
sources intact. Read-only planner/review found no actionable issue.
Results:41/150,7/50 severe; true1/4/5 on150=19/3/18. True5 on50=6/6. Outer
lambda1,identity,identity,10,1; full15010. Surprise: slight inner NLL gain does
not survive outer validation;50 predictions all unchanged. Communicated to user.
Gate FAIL; preserve baseline and human scores. Updated report/plans and portable
CSV/JSON audit artifacts. Optional next hypothesis: fixed ordinal decoder for
excess error beyond±1 with constant3 control, not implemented. No push requested.

## 2026-11-08 — Fixed ordinal tolerance±1 decoder

User: TDD fixed ordinal decoder, compare150/50 includingconstant3, analyze>=2 and
true1/4/5; noLLM/newlabels/DB. Predeclared excess loss max(|k-y|-1,0), tie1e-12
closest to native lower median then lower action; normalize native p, no floor.
Zero fit/tuning. Extracted existing v3 validator to shared public loader unchanged.
Consumed frozen class-bias comparison CSV with hash/identity binding; no nested
artifact copying or comparator refit. Original scores/columns preserved.
TDD red→green: missing evaluator/manual cost example; missing report/constant3
excess assertions.19new tests,1088passed,78skipped,479subtests; Ruff PASS offline.
Independent Decimal50-digit audit200actions, metrics/gates,6 label-isolation
checks in temporary resealed fixtures, byte-identical replay, v3 extraction replay,
210 original sources intact. Planner/read-only review found no actionable issue.
Result46/150 and6/50 severe, excess47/7; native43/7,constant3 73/6,baseline11/13.
True1/4/5 on150=25/2/19,50true5=6/6. Surprise: estimated risk improves while real
pilot excess worsens45→47. User informed. Gatebaseline/constant3 FAIL. Preserve
baseline and human scores; stop automatic iteration through decoder variants,
consolidate evidence before changing input information. D1simple remains deferred.
Updated report/plan and flat artifacts. No push requested this iteration.

## 2026-11-08 — Publish temperature, class-bias and ordinal experiments

User requested push of local commits and updatePR90, noLLM/DB. Discovered PR90
already merged at2146698 while its branch remained55d893f. Reported this change
to user; a merged PR cannot absorb later commits. Explicitly fetchedmain and
verified its tree matches55d893f; fast-forward pushedaf40a03,55818f6,dc026a8.
Created follow-upPR91 targetingmain, preserving PR90 history. PR descriptions
include severe/excess150/50, class1/4/5, constant3, audit evidence and rejection
of automatic promotion. Updated plans to point toPR91 and markPR90 merged.
Rechecked all three artifact manifests and auditPASS; prior1088passed/78skipped/
479subtests remains applicable: no runtime code changes during publication.
Diff whitespace check accepts CSV CRLF via command-local cr-at-eol; frozen CSV
bytes and hashes preserved. No model calls, DB changes, inference or new labels.

## 2026-11-08 — Next-step recommendation after PR91 merge

Confirmed PR91 merged at1696998. Reviewed negative v2 and postprocessing results,
local lexical schema and existing FineWeb/CoRoLa artifacts. Recommendation for
remaining Omni work: bounded evidence-grounded input experiment, not another
postprocessor; separate raw exact-form corpus counts from vetted usage contexts,
retain no-D1 comparator using same evidence, no human/predicted rarity in prompts.
Prepare coverage/provenance first, then predeclare at most three Score arms on
existing150/50; new inference requires a subsequent execution request. Local
concordances may be noisy or unavailable; do not infer level5 from non-occurrence.
Checked publisher card: Romanian not listed; publisher recommends d1-2B for
non-audio tasks. Text-only switch remains deferred per user preference. No new
model inference, DB changes or human evaluations. Advice only; no experiment run.

## 2026-11-08 — Offline usage-evidence package for200 forms

- Task: TDD local wordfreq/FineWeb/CoRoLa evidence pack and context/coverage audit;
  no D1 loading, new human ratings or DB operations. Worked in existing isolated
  d1-score-v3-code checkout, new branch codex/d1-usage-evidence; root checkout untouched.
- Reused strict source/lexical loaders, pre-agreed CSV seam.13 red/green tests;
  offline CLI, explicit missingness, source-bound identities/hash manifests,
  all-context audit and eligible-only payload, deterministic replay, no scores.
- Existing FineWeb retains321 snippets/166 forms, first two casefolded witnesses;
  CoRoLa has counts but no local concordances. Source counts pool senses/POS/names;
  never corrected total counts from a two-snippet audit.
- Initial semantic review154 eligible/97 rejected/70 unresolved. Second review
  corrected two „mai ales” POS labels and changed unsupported „cât despre…” to
  unresolved. Final153 eligible/97 rejected/71 unresolved,91 forms (84/150,7/50).
  Draft inputs/package retained locally; final inputs-reviewed/package distinct.
- Numerical support wordfreq106, FineWeb166, CoRoLa193; union193/200. No local
  definition for57 forms (19/150,38/50). This limits evidence readiness on50;
  missing definitions/contexts are not proof of rarity. User scores unchanged.
- Verification:1101passed,78skipped,479subtests; Ruff; all6 artifacts replay
  byte-identical,15 input hashes unchanged; independent local audit. Audit script
  initially assumed numeric strings everywhere; corrected to account for original
  FineWeb empty frequency at count0 and frozen wordfreq missing cells.
- Plan/report updated; package remains local under existing CoRoLa noncommercial
  research regime. Next: fixed A lexical/B+frequencies/C+eligible-context experiment
  with context-budget preflight, no retuning50; model run not part of this task.

## 2026-11-08 — Three-arm D1 usage comparison,600 sequential requests

- User authorized TDD + fresh A lexical, B +frequency/dispersion, C +eligible
  contexts on existing150/50; no human scores in prompts, no DB writes.
  Reused prior approved CSV/transport seams and planner review; no new ratings.
- Added strict usage-pack collector on D1Scorer/run_campaign; preserves lexical
  evidence in all arms, omits context key when unavailable. Common question and
  native Score/median fixed before inference. Extended existing runner/comparator
  via explicit usage-v1 path; legacy v2 tests retained. Reusable preparation script.
- TDD red/green for projection, malformed inputs, bool-as-count, runner routing,
  absent-generator connection refusal, and true1 regression detection; additional
  freeze/budget/resume regressions.17 new tests, full1118passed/78skipped/
  479subtests; Ruff PASS. No model inference in tests.
- Frozen600 calls completed, zero failures/retries/overlap; original D1 F16 hash,
  context16384,parallel1. Historical same-lexical token receipts + ASCII additions
  +2048 reserve yielded bound10332; actual maximum6759. RAM proxy22.42GiB pre-load,
  minimum13.57GiB. External Qwen reappeared:5 authorized unloads. Own D1 unloaded.
- Audit independently checked every request/probability/native median/token count,
  protected229 source files, strata/native control joins and all metrics/paired
  effects.109 no-context forms had identical B/C requests, probabilities and levels.
  Human references entered only post-inference analysis; original scores intact.
- Severe150/50: baseline11/13,native historical43/7,constant3 73/6,A60/6,B58/5,C56/5.
  B−A avoids8/1,introduces6/0; C−B avoids3/0,introduces1/0. True1 severe40→45→43
  of51; true5 18→12→12 of22, and5→4→4 of6. No1/5 predictions in any new arm.
  Both acceptance gates FAIL; no promotion or full-inventory extension.
- Surprise: frequencies shifted28 forms toward rarer and only2 toward common;
  overall mild gains conceal true1 regression. Prior same-lexical v2/B already
  had59/6 severe errors, so fresh A's60/6 cannot be blamed entirely on new corpus
  instructions. Contexual additions helped3 common forms but harmed cât; excluded
  cât-despre context remained excluded. Context availability only7/50.
- Reports/plans updated; corpus-containing requests stay local. Next recommendation:
  small representation/monotonicity diagnostic before another200-run, no label-derived
  bins, no new user work. No extra inference beyond600, no database connections/writes.
- Final independent review recomputed all reported counts/examples/directional
  changes and resource figures; no substantive issues. Offline comparator replay
  byte-identical (CSV/report/manifest); published artifact hashes verified.

## 2026-11-08 — D1 per-million and monotonicity diagnostic

- User authorized TDD + limited sequential diagnostic, no human scores in prompts
  or DB changes. Reused pre-agreed CSV/transport seams and existing model runner.
  Planner reviewed design before freeze; no new ratings or reference-label reads.
- Fixed144 calls:12 label-blind forms ×6 profiles ×raw/ppm. Sample uses per-cohort
  positive-frequency quantiles plus seeded censored IDs. Synthetic profiles mark
  hypotheses explicitly, isolate frequency vs dispersion and share midpoint;
  low/high/axis labels never enter model state. Lexical/missingness unchanged.
- TDD caught provenance hash captured too late in analysis and receipt field
  mismatch(level vs rarity_level). Filesystem-boundary mutation regression now
  rejects publication; native median/CDF-crossing/flatness/coherence tested.
 17 new tests; full1135passed/78skipped/479subtests; Ruff PASS.
-144/144 calls complete, no retries/overlap. RAM proxy21.05GiB pre-load,min10.55;
 242 protected inputs intact. Qwen unloaded twice under existing authorization;
 own D1 unloaded. Actual max6747 tokens < conservative9807 < context16384.
- Raw→ppm material CDF violations: frequency10/24→9/24,dispersion1/24→0/24.
 Numeric frequency violations worsen17→22; responsive forms0→2 of12 for frequency,
 0→0 for dispersion. Gate FAIL. All12 ppm means rise on10→100ppm; all synthetic
 ppm medians unchanged(9 words at3,3 at2). Distributions move, so not exact flatness.
- Surprising consistent U-shape flagged to user:1→10ppm lowers mean for all12,
 10→100 raises it for all12. Same real information changes only otel3→2; no
 accuracy claim made without human labels. Independent review confirmed all counts.
- Post-hoc only, no new calls: existing low-frequency/high-dispersion profiles
 increase rates/count/docs/hosts together×10,mentions/doc fixed1. Still5/12 material
 violations,3/12 responsive. Gate unchanged; interpret fixed-dispersion caveat.
- Independent Decimal/source/sample audit and numerical CSV/report replay passed.
 Plans/research updated; numeric inference remains exploratory, no production
 scorer/upload changes. Recommend deterministic numeric handling and a separate
 lexical-validity D1 diagnostic on existing audited contexts, with unknown option;
 not global count corrections or rarity promotion from two witnesses.
- Final independent review verified all report figures and post-hoc limits;
 clarified raw comparison gate applies to material CDF violations specifically.
 Published artifact hashes verified; corpus-containing requests remain local.

## 2026-11-08 — D1 context form/sense/POS compatibility pilot

- User authorized TDD implementation + sequential D1 pilot on existing audited
  witnesses, unclear option, no audit labels in prompt, no DB changes.
- Added semantic Choice3 CSV seam, durable per-context receipts/replay, strict
  probability/source/model validation and offline comparator. Reused existing
  model/RAM/generator lifecycle; no fake rarity scores or production changes.
- RED/GREEN slices: missing collector; duplicate replay; absent comparator;
  absent freeze preparation; misattributed manifest/model provenance.14 newtests;
  full offline suite1149passed78skipped479subtests, RuffPASS.
- Frozen321contexts166forms, all decisions included.321successes, zero retries,
  max6090tokens vs10522bound/16384context. RAM21.85GiB before/min13.16GiB;
  Qwen unloaded3 times under prior authorization; ownedD1unloaded;403protected
  inputs unchanged. Offline replay byte-identical; independent receipt audit.
- Matrix rows audit compatible/incompatible/unclear: [40,2,111],[4,11,82],
  [4,0,67].260/321unclear;40/48acceptances agree,recall40/153.4clear false
  acceptances vs audit: otel×2,pag,dorian.4audit-unclear accepted;2eligible rejected.
- Surprise: even167/228contexts WITH definitions unclear; missing definitions
  alone do not explain abstention. Both otel/steel snippets accepted despite hotel
  evidence and explicit exact-diacritic instruction. Flagged to user.
- No scores/audit/counts changed, no human evaluations requested, noDB. Updated
  plan/research/ADR; next proposed experiment: independent semantic axes, same
  inputs, frozen aggregation. Dataset is development, not fresh validation.

## 2026-11-08 — D1 sequential spelling/POS/sense decomposition

- User authorized TDD three-axis pilot on the same contexts, no audit in prompt,
  noDB. Used existing CSV/transport/report seams; planner review perAGENTS.
- Reused collector via fixed variant, preserved legacy joint question. Three
  single-question passes963calls; TypeSafe primary docs describes multiquestion
  parallelism, so avoided grouped requests. State identity verified againstbaseline.
- RED/GREEN: unsupported variants, missing paired aggregator, axes preparation,
  baseline model mismatch.12additionaltests;1161passed78skipped479subtests,RuffPASS.
- Historical implementation verified via explicit f3f1f08 Git blobs; old manifests
  unchanged. Baseline model/weights/runtime equality and completecontextgrid frozen.
-963/963successes,406.6sec, no overlap/retries; max6077tokens<10442bound/16384ctx.
  RAM21.61GiB before/min9.40GiB; authorizedQwenunload7, ownedD1unloaded.
 742protectedinputs unchanged. Raw corpus/requests local; prediction/report export.
- Newmatrix [38,101,14],[2,90,5],[5,58,8]; baseline [40,2,111],[4,11,82],
  [4,0,67].14eligible acceptances gained16lost. Rejected accepted4→2 (otel×2remain),
  unresolved accepted4→5. Abstention260→27; globalagreement rises butbalancedfalls.
- Surprise flagged: POS rejects92eligible, sole rejectingaxis63times, incl obvious
  noun contexts; grafie37eligible rejected. All93no-definition contexts remainunclear
  on sense but82rejectedaggregate. Source/axis consensus is not independentproof.
- Independent receipt audit and byte-identical offline replay. No labels/scores/
  counts/DB changes, no new evaluations requested. No promotion. Nextproposed:
  observedPOS category recognition then deterministicmetadata comparison, notyet run.

## 2026-11-08 — D1 observed POS with deterministic category membership

- User authorized TDD, sequential existingcontexts, audit-free prompts, noDB.
  Reused confirmed CSV/HTTP/report seams and planner review perAGENTS.
- ObservedPOS variant sends onlyword/context,19Choicecategories. Deterministic
  category-only matcher preserves rawPOS and per-sense restrictions/provenance;
  morphology explicitlynotinferred. Reuses saved spelling/sense, no new callsforaxes.
- RED/GREEN observation/CSVreport, mixedlabel→unclear, standalonegender→unknown,
  preparationmode; ties/schema/replay regressions.20newtests;1181passed78skipped
  479subtests,RuffPASS. Historical hashes validated d8694d0/f3f1f08.
-321/321successes,81.3sec, no overlap/retries; max798tokens<11859bound/16384ctx.
  RAM21.51GiBpre/min11.86GiB; Qwenunload2authorized, ownedD1unloaded.
 1398protectedinputshashes unchanged; rawcorpusrequests remainlocal; noDBwrites.
- Newmatrix [47,56,50],[1,74,22],[5,45,21].25eligibleacceptances gained16lost
  vs prioraxes.50cohort losesall5, now0/12eligibleaccepted. Remainingfalseacceptotel.
- ExplicitPOS reference153available/129unambiguous, allselectedeligible:57/129match;
  constantnoun81/129posthoc. Other104; median native maxprob0.184; only1above0.5.
- Surprise flagged: allowedPOS can mask wrongobservation (nordicnoun vsadj,
  idiotadj vsnoun), bothfinallyaccepted.47eligibleacceptances !=47correctPOSanalyses.
- Independent native audit and byte-identical offline replay. No humanlabels/scores/
  counts changed. No promotion. Verified official spaCy Romanianmodel docs/card
  for proposed dedicatedPOSbaseline; no install/download/inference of that model.

## 2026-11-09 — Romanian spaCy POS baseline

- User request: TDD, identical contexts, compare D1 separately150/50; no new
  evaluations, LLM calls or DB modifications. Used Matt Pocock TDD; planner review.
- Added isolated spaCy3.7.5/ro_core_news_sm3.7.0 adapter, exact-offset native
  token receipts, deterministic canonical POS mapping and replayable CSV reports.
  Source/POS/score audit absent from model input.46 added tests,1227 passed,
  78 skipped,479 subtests; offline guard and Ruff pass.
-321 sequential CPU inferences,1751 historical inputs unchanged. Direct agreement
 112/129 vs D157/129;150105/120 vs54;50 7/9 vs3. Paired63 corrected/8 regressed.
- Hybrid eligible accepts47→71, rejected-audit accepts1→6. Three incoherent
  contexts, foreign-language flanc, both otel-as-steel witnesses accepted. No
  promotion; POS is useful observation but cannot certify semantic eligibility.
- Native failure/ambiguity handled separately;305 unique,11 repeated same,
 3 tokenization mismatch,2 multiple categories; AUX missing VerbForm adds one
  unclear category.17 direct mismatches all uniquely aligned.
- Review added red→green control source hash regression after inference; no
  mapping change or repeated tagging. Original source snapshot matches frozen
  SHA; final comparison.csv unchanged; offline replay byte-identical.
- Surprise: current generic dependency resolution for old spaCy selected a CLI
  combination missing click. Isolated functional pins typer0.9.4/click8.1.8/
  weasel0.3.4 recorded. Model12MiB, env134MiB; no global installation.
- Correction: initial planner interpretation of escaped tool display as literal
  backslash-n was wrong. Character inspection:181 real newline contexts, zero
  literal backslash-n. Corrected commentary/docs; inference preserved text bytes.
- Next: offline per-occurrence POS/morphology→local senses/restrictions package,
  separate language/quality diagnostics; audit evaluation-only, no word exceptions.

## 2026-11-09 — occurrence/sense links, language and surface-quality diagnostics

- User request implemented with Matt Pocock TDD at existing CSV seams; planner and
  independent verification. No new human evaluations, LLM/spaCy calls or DB.
- Reused321 contexts;335 exact occurrences and2019 local sense links. Candidate
  identity includes offsets and sense/lexical hashes. Per-sense POS and explicit
  number only; raw grammar/relations preserved, semantic confirmation unclaimed.
- Added isolated langid1.1.6/numpy1.26.4 adapter,97 languages;625 unique sequential
  local classifications with durable receipts. Full/local text separated. Surface
  diagnostics remain distinct from semantic coherence. No word-specific rules.
- TDD33 new tests: restrictions, multiple occurrences, uncertainty, quality,
  provenance, source/audit invariance, fail-fast/resume, paired comparison/replay.
  Suite1260 passed,78 skipped,479 subtests; Ruff PASS.2089 protected inputs and
  frozen implementation unchanged. Independent metrics/link/hash review passed.
- Results: binding no changes;21 number matches,zero mismatches across9 senses.
  Language removes bad flanc acceptance but loses eligible versant/cioareci/
  implementa; quality removes one unresolved zirconiu acceptance. Combined150
  eligible66→63,rejected3→2,unresolved4→3;50 unchanged5/3/0. No promotion.
- Surprise flagged: a local language detector ranks some
  Romanian fragments as Spanish/Slovenian/Italian; raw rank/score isn't calibrated
  correctness. More precise POS/number links do not distinguish hotel vs steel.
- Next: retain evidence package; separate future same-occurrence semantic pilot,
  candidate/none/unclear plus independent quality result. No threshold tuning on
  these results, no new user annotation work. Scores and baseline unchanged.

## 2026-11-09 — exact-occurrence D1 sense pilot

Request: TDD; exact occurrence + candidate senses + unclear; sequential calls,
no audit in prompt, compare150/50; no new human evaluations or DB modifications.
Continued in isolated d1-score-v3-code checkout, codex/d1-usage-evidence.

Implemented CSV collector/replayer with all local senses (no POS exclusion),
source index/hash mapping, parent definitions, exact offsets, native dynamic
Choice, none_supported/unclear, deterministic missing-sense abstention. Added
frozen-request/budget preparation, existing guarded-runner branch and resource
verifier.23 added tests; red/green at CSV/HTTP/report seams, plus repeated-occurrence
regressions.1283 passed,78 skipped,479 subtests; Ruff PASS.

Surprises caught before load: Python negative slicing accepted a negative offset;
fixed bounds with regression. Candidate projection initially omitted definition
parents; fixed with anaphoric-sense test. Independent planner review found runtime
fixture passed config directly whereas runner records a metadata wrapper; fixed
fixture first (red), verifier validates protocol/runner/weights/load metadata.

Frozen240 calls/335 occurrences;95 no-definition abstentions (93 prior no-sense
statuses +2 unaligned elefant). All321 contexts/166 forms retained. Actual240
complete sequential calls, max6712 tokens vs13435bound/16384context, ~132seconds.
RAM21.28GiB before load/min13.29GiB during calls. Qwen unloaded3times under earlier
authorization, generator guard respected; ownedD1 unloaded;2034 protected inputs
unchanged. Verification PASS and byte-identical offline report/comparison/replay.

Independent arithmetic review: hybrid150 eligible66→76 (+21/-11), rejected3→5
(+3/-1);50 eligible5→4 (țărancă), rejected3→3. Flanc repaired; otel still wrongly
hotel; dorian/roman proper names and incoherent acoperire newly accepted. Tanc,
semn/la reject despite candidates. No promotion; no gold sense-ID accuracy claim.
Only21/79 contexts on50 have definitions/inference; report full and called strata.

Updated focused/global plans, ADR, report with versioned CSV/protocol/resource
proof. Next: offline candidate-count/margin/selected-sense-POS diagnostic, then
separately authorized contrastive occurrence–single-sense experiment. Scores and
DB unchanged; no new human tasks. Local commit only; no push/PR requested.

## 2026-11-09 — offline sense-distribution and selected-POS diagnostic

User authorized next promised offline step; no new LLM/model load, human labels,
DB changes or score updates. Active checkout d1-score-v3-code, branch
codex/d1-usage-evidence. Read lessons; reused Matt Pocock TDD approved CSV/report
seams and planner read-only review/recalculation.

Added d1_sense_diagnostic CSV module + offline CLI. Strict native/source replay
before diagnostics; selected sense index/hash linked to same-occurrence saved
POS/number. Top/runner-up probabilities, decimal margin, decoded-choice probability,
sense mass and fixed bins; missing values remain missing. Context minimum and
any-POS-mismatch; fixed p<.5/margin<.1/POS/union abstention probes only on current
hybrid-compatible, costs counted once per context. No threshold fitting/promotion.

15 new tests;1298 passed,78 skipped,479 subtests; Ruff PASS. Red/green captured
exact .5-.4 boundary misclassified by binary floating point; fixed Decimal
subtraction, not an arbitrary epsilon. Regression checks empty/tied distributions,
second-sense provenance, uncertain POS, repeated occurrences, failed source hashes,
no HTTP, atomic no-overwrite, runtime proof and identical replay.

Offline run/replay with network/DB guard:335 occurrences/240 native/95 automatic;
321 contexts,166 forms.150 POS removes1 bad/loses6 good; p removes4/loses48;
margin removes4/loses18.50 p removes1/loses2; margin removes0/loses2; POS unchanged.
Union equals p only on these data. Independent recomputation matches. All replay
CSVs/JSON/proof identical and original sources intact.16 selected-POS mismatches;
7 affect accepted contexts. Otel/hotel×2 still passes all probes.

Updated focused/global plans, ADR, research CSV/JSON, lessons. No promotion;
next recommended experiment is fixed-answer individual occurrence–definition
verification with deterministic bounded selection, not another fitted threshold.
No push or PR requested; local semantic commit.

## 2026-11-09 — bounded pairwise D1 semantic pilot

User requested the next planned pilot. Used existing approved CSV/HTTP/report TDD
seams and proactive planner review. Active checkout d1-score-v3-code, branch
codex/d1-usage-evidence. No new human ratings, scores or DB modifications.

Added d1_sense_pairs module and preparation CLI; extended existing resource runner
and verifier rather than duplicating lifecycle/memory gates. Historical control
verification uses explicit Git revision and every frozen code SHA; runtime runner
hash is checked against archived code, not current file. Old manifests unchanged.
Prompt receives exact occurrence, one definition and its parents/POS/restrictions;
no audit, references, cohort or previous choices. Three labels, strict native
probabilities/ties, durable receipts and failed-checkpoint blocking.

Frozen hash-based whole-context sampling,60pairs/cell by cohort/candidate count:
209pairs,53nativecontexts plus93 definitionless contexts.153occurrences in146contexts;
150=32native+35automatic;50=21native+58automatic. Both criterion orders per pair,
AB/BA105/104,418calls capped500. No synthetic negatives with unverified semantics.
All senses/occurrences retained for selected contexts; zero-definition abstention.

16 added tests;1314 passed,78 skipped,479 subtests; Ruff PASS. Regression for dict
order drift (dict equality insufficient), whole-context repeated-occurrence cost,
source completeness/no audit, historical runner hashes, zero HTTP without senses,
any-supported aggregation, order disagreement→unclear, tie/foreign-label failures,
resume and complete runtime verification. Planner review and independent source
projection/count analysis found no remaining blockers.

Actual418sequential calls in97.9s, max830tokens vs5456bound/16384context; RAM22.38GiB
before/min15.76GiB at requests;Qwen unloaded2times under prior authorization.
OwnedD1 unloaded;2383 protected inputs intact; resource proof PASS and offline
replay byte-identical. Independent arithmetic/case review agrees.

Result:150 Choice17eligible/1rejectedaccept→normal7/0,reverse8/0.50 Choice4/3→4/1,
recoveringțărancă but losingtunet. Otel inoxidabil repaired; fontășiotel still hotel.
Euro/funcționare/amnistie/caz/diorit/idiot lost; gentleman only recovered in reverse.
21/209 pair labels differ; unclear20→1,3 hybridcontexts differ (gentleman/caftan/
zirconiu), zero on50. No gold pair labels. Count gains from circular definitions
or global quality audit do not certify sense correctness.

Updated focused/global plans, ADR, report/artifacts and lessons. No promotion;
recommend stopping successive D1 prompt tuning and one alternative GPT evaluator
comparison on frozen pairs to separate model limits from task/data issues.
No alternative model called, no new human work. Local semantic commit only.

## 2026-11-10 — GPT Luna low, frozen209 occurrence–sense pairs

User requested the same209 frozen pairs, sequential, without audit/ratings in prompt,
new human evaluations or DB changes. Reused approved CSV/transport/report TDD seams,
Matt Pocock TDD and OpenAI Docs; read-only planner review. Configured gpt-6-luna low
through Codex0.167.0; native session events do not attest provider model identity.

Extracted shared native JSONL parser, preserved rarity validator; added blinded
semantic collector, read-only comparator and sequential/replay scripts.15 new tests:
input/criterion order drift, audit leakage, duplicate rows, strict schema, fail/stop
resume, native session reuse, tampered CSV/extra receipts, finite timestamps,
multiple senses/occurrences and retained no-definition contexts.1329 passed,
78 skipped,479 subtests; Ruff PASS. Comparator replays a copy so tampering cannot be
silently repaired. Native process commands/results/intervals and archives verified.

209 accepted pairs;210 client attempts. Attempt50 timed out180s with only thread/
turn-start, no observed answer/tool or stderr. Archived raw attempt and explicit
recovery decision; retried unchanged request, preserved49 completed receipts.
No claim that provider inference never started or cancelled immediately. Sequential
client intervals verified. Zero observed tool calls;2383 protected inputs unchanged;
D1 historical proof and two byte-identical offline comparisons; no local models/DB.

Native150 D1normal7eligible/0rejectedaccept→Luna14/1 (+8/-1, martor lost).
Native504/1→4/0 (tunet gained,urni lost,secondotel fixed). Choice-list15017/1 still
has better eligible recall. Sense-only Luna19/23 and10/12 eligible, but grafie/POS
suppress5/6 valid contexts. Sexual is global-quality rejection, not demonstrated
wrong semantic meaning. Țărancă supports circular and writer submeanings while
contradicting explicit rural parents: aggregate success hides inconsistent logic.
Pair agreement133/209 normal,152/209 reverse; no independent sense gold.

Published comparison/provenance, updated focused/global plans and previous next-step
pointer. No promotion. Next: offline fixed spelling/sense ablation with current POS,
quality separated, compound/circular and parent-child consistency diagnostics; no
new LLM, ratings or DB needed. Independent counts/review passed. Local commit only.

## 2026-11-14 · Offline spelling and sense simulation

TDD at the saved CSV → comparison/report boundary, 13 new cases. Bound inputs to
the prior replay, verified all frozen spans, retained definitionless occurrences,
and reproduced both saved controls. Exact spelling recovered eligible contexts on
150/50 by +2/+1 with D1 senses and +3/+4 with Luna. Luna added one rejected and
one unresolved context on 50. No previous acceptances lost. Updated plans and
published per-context CSV and matrices. Independent arithmetic matched all 584
predictions, replay byte-identical. Offline suite passed with 1342 tests, 78
skipped and 479 subtests. Used existing evidence only, zero model calls or DB writes.

## 2026-11-14 · Same-form, same-sense confirmation across documents

Implemented the frozen CSV → comparison/report experiment with TDD. A witness
must pass the same model's initial exact-form, sense and POS gates in the same
cohort. Used the normalized document-content digest and full lexical sense digest.
All occurrences require confirmation. Audits were used only for measuring costs.
The outputs include 40 directed occurrence/sense witness links.

150: D1 lost 5 eligible contexts and removed 1 unresolved acceptance. Luna lost
9 eligible and removed 1 rejected acceptance. 50: each lost 1 eligible and
removed 1 rejected acceptance. The unresolved Luna title for ceruit survived.
Recommend optional corroboration metadata and explicit document coverage.
Updated focused and global plans. Ten new cases, 1352 tests passed, 78 skipped,
479 subtests, Ruff passed. Replay byte-identical, independent counts matched
292 predictions. Offline guard active, no new evaluations or project DB writes.

## 2026-11-14 · Optional second-document evidence export

Added frozen per-model occurrence, sense and second-document provenance to the
usage export with TDD. Flagged single retained and single selected document
separately, including explicit zero counts. Verified all 200 forms, 321
contexts and 40 directed links. Full replay byte-identical, prior CSV fields
and A/B/C inputs identical. 1356 tests passed, 78 skipped, 479 subtests passed.
Documented the offline command, 150/50 results and next diagnostic in both
plans. Used saved predictions, audits and local files throughout.

## 2026-12-13 · Offline project review

Compared GitHub main 1696998 and local 9e46192. Temporary CSV repros showed
perfect Step4 gates for contradictory duplicate IDs and blank L1 forms,
Step3 fallback 4 with two missing runs, and a stale score assigned across
word/POS by ID. A rejecting offline executor left a started Luna receipt.
Reviewed resume order, absolute paths and concurrent update handling.
Offline suite 1356 passed, 78 skipped, 479 subtests. Review only.

## 2026-12-13 · Pipeline integrity

Published 15 D1 commits separately at 9e46192. Branched from main 1696998.
Reproduced contradictory IDs, blank words, missing inputs, stale form/POS,
and late write conflicts with offline regression tests. Added guards before
scoring, comparison, rebalance and upload. Preserved partial run coverage,
human-policy row diagnostics and wordfreq validation errors. The test suite
used fake cursors and model clients with network and DB access blocked.
scripts/check.py passed with Ruff, 1103 tests and 479 subtests. 78 skipped.

## 2026-12-13 · D1 branch integration

Merged main 832781c after #92 and #88. Retained both journal histories and
the local review note. Offline scripts/check.py with PyArrow 23.0.1 passed
Ruff, 1371 tests and 479 subtests with 78 skips. All five saved export
hashes matched. No inference or database access.

## 2026-12-13 · Experiment integrity after #93

TDD on Luna offline replay, sequential history validation, writer exclusion,
D1 model identity and pre-load checks, plus relative evidence/receipt manifests.
Historical replay reproduced 209 pairs with 211 files byte- and mtime-stable.
Strict runtime verification stopped because the pinned Codex 0.167.0 executable
was absent. Documented the narrower receipts-only CLI and path compatibility.
Offline full run passed 1386 tests, 479 subtests, 78 skipped. Final focused
run including the extra receipts-only CLI regression passed all 97 tests.
Ruff passed. No live inference or database activity.

## 2026-12-13 · Semantic campaign consolidation

Merged #94 verified at 3ed1506. Shared manifest, history and atomic CSV handling
between Luna and D1. Consolidated D1 Choice transport and receipt validation.
Red/green regressions reproduced reordered criteria, orphan CSV adoption,
partial writes and unexpected model output on a local abstention.
Offline replay reproduced seven D1 CSVs (2358 rows) and 209 Luna pairs.
All 211 Luna campaign files retained their bytes and mtimes.
Offline scripts/check.py passed Ruff, 1397 tests and 479 subtests with 78 skipped.

## 2026-12-14 · D1 calibration reporting

Started at merged #95 (ba73877). Red then green at the CSV interface for
missing severe cases and missing shared code provenance. Consolidated four
reports and removed recursive fold report generation. Replayed 150/50 offline
in a temporary directory. All 14 historical result files matched byte for
byte. The new affine union includes 102 forms across seven methods.
Ruff clean, 1399 passed, 78 skipped, 479 subtests passed. No inference or DB.

## 2026-12-14 · Atomic D1 evaluation publication

Started from merged #96 (a4808d0). TDD reproduced late reference changes,
concurrent empty-directory replacement, changed nested predictions and missing
severe exports. All four evaluators now share publication. Fourteen regressions
passed. Replayed 150/50 offline with 14 historical results byte-identical.
Ruff clean, 1413 passed, 78 skipped, 479 subtests passed. No inference or DB.

## 2026-12-14 · Offline archive verification

Started at merged #97 (f98223b). Reproduced acceptance of a corrupted inner
report through ordinal reuse. Added recursive checks and a read-only CLI.
All four original and relocated archives passed. All 48 local files retained
their bytes and mtimes. Offline replay matched 14 historical results.
16 new tests. Ruff clean, 1429 passed, 78 skipped, 479 subtests passed.
No inference, new labels or DB operations.

## 2026-12-14 · Semantic D1 CSV replay

Started from merged #98 (d0a04e7). Reproduced acceptance of resealed wrong
labels, predictions, distributions, risks and severe lists. Shared deterministic
prediction code between evaluation and read-only replay. Changed the old
ordinal tampering test to require rejection while retaining label independence.
25 new tests. Four historical archives verified, 14 replay files byte-identical.
Ruff clean, 1454 passed, 78 skipped, 479 subtests passed. No inference or DB.

## 2026-12-14 · Offline D1 report validation

Started from merged #99 (7fe2bb3). Reproduced acceptance of nine resealed
metric or gate changes and two boolean/integer substitutions. Consolidated
report generation and validation across four experiments. Added 15 tests.
Ruff clean, 1469 passed, 78 skipped, 479 subtests passed. Historical replay
matched 14 files byte for byte. No model calls, new labels or DB operations.

## 2026-12-14 · Fit membership isolation

Started at merged #100 (2397c43). Reproduced acceptance of substituted
training IDs and groups, leaked inner validation forms and missing
candidates after resealing. Added 35 tests covering archival checks,
publication and ordinal reuse. No recorded contamination across 18 primary
fits and 125 inner splits. All 14 historical results matched byte for byte.
Ruff clean, 1504 passed, 78 skipped, 479 subtests passed. No inference or DB.

## 2026-12-14 · D1 Score runtime replay and nested loss verification

Started at merged #101 (ad0d3b2). Unloaded idle Inkling twice after it
returned. Verified model hash and RAM, ran 200 frozen A requests sequentially
without labels in 61.86 seconds. D1 stayed loaded. Native levels matched
199/200. Replayed 125 validation losses, 30 pooled means and six selections.
All selections stable. Five new regressions. Ruff clean, 1509 passed, 78 skipped,
479 subtests passed. No DB operations or changes to existing scores.

## 2026-12-14 · Selective D1 overrides

Stacked on open #102. Fixed rules before scoring. Reused both native
distributions with grouped CV150 and separate challenge50. Combined rule
changed six plus two scores in simulation only. One new severe pilot error,
one avoided on 50. Both runs gave identical decisions. Baseline retained.
Six tests added. Ruff passed, 1515 passed, 78 skipped, 479 subtests passed.
No new model calls, labels or database operations.

2026-12-14 — D1 4→3 document confirmation after #103. TDD on CSV joins,
document deduplication, exact POS support, abstention and label isolation.
321 bound contexts, 95 forms with two witnesses. Severe 11/150 and 10/50
vs 11 and 13. Documents alone regress at true 5. Frozen Nov/Dec outputs
identical, offline replay byte-identical. Ruff clean, 1522 passed, 78 skipped,
479 subtests passed. No inference, DB access or score writes.

2026-12-14 — Offline document coverage after #104. TDD on label-free CSV
coverage and invalid inputs. Reused full150 and 1,000 saved Score distributions.
830 local spaCy observations. Confirmed 3/50 and 16/950 proposals. All reviewed
decisions reproduced. Both replays byte-identical. Ruff clean, 1529 passed,
78 skipped, 479 subtests passed. No LLM, new ratings or DB access.

2026-12-14 — Offline audit of 91 unlabelled document-only disagreements after #105.
All fail the calibrated gap, nine meet the directional margin. 86 lack lexical
senses. GPT 2 on 38. Rechecked membership and GPT against the saved comparison,
byte-identical replay. Ruff clean, 1539 passed, 78 skipped, 479 subtests passed.
No LLM, rating, DB or score change.

2026-12-15 — Fixed D1 gap relaxation after #106. 14 TDD regressions.
Relaxed severe 11/150 and 8/50 vs strict 11 and 10. No new severe errors.
Both snapshots independently checked against class masses, replay byte-identical.
Ruff clean, 1553 passed, 78 skipped, 479 subtests passed. No LLM, rating or DB access.

2026-12-15 — Residual audit after #107. 10 severe errors outside baseline 4,
7 underestimates with both contexts rejected, 3 overestimates. 12 within
tolerance also have two rejections. Cross-checked 321 original decisions.
13 TDD cases, Ruff clean, 1566 passed, 78 skipped, 479 subtests passed.
Replay byte-identical. No LLM calls, new ratings or DB access.

2026-12-15 — Ambiguity screen after #108. 106 positive wordfreq forms.
Broad flags caught 5/7 severe underestimates with 19 within tolerance.
Narrow flags caught 2/7 with three exact controls. Counts and replay
byte-identical. Ruff clean, 1579 passed, 78 skipped, 479 subtests passed.
No ratings, score changes, LLM or database access.

2026-12-15 — Offline spelling + POS coverage after #109. Reproduced 5/5
reviewed decisions, 0 flags. 14/144 unlabelled flags, 10 with two definite
noun conflicts. 12 TDD cases, Ruff clean, 1591 passed, 78 skipped, 479 subtests
passed. Extraction and replay byte-identical. No LLM, rating or DB access.

2026-12-16 — Definite noun audit after #110. 500 contexts across 250 distinct
forms. Separated lumina and seven unlabelled flags. 2/7 severe underestimates
still detected. Independent source check on all 19 alerts. Ruff clean, 16 new
TDD cases, 1607 passed, 78 skipped, 479 subtests passed. Extraction and replay
byte-identical. No inference, new ratings or DB access.

2026-12-16 — Combined screen after #111. 500 local CPU spaCy passes. NER
and abbreviations add two false alarms. CoRoLa aggregate case control reduces
excess only. Relaxed D1 plus spelling/POS reaches 9/150 and 8/50 severe.
Ruff clean, 16 TDD tests, 1623 passed, 78 skipped, 479 subtests passed.
Extraction and replay byte-identical. No LLM, rating, DB or upload operations.

2026-12-17 — Combined offline export. TDD, 14 new cases. Cross-checked
1,000 identities, baselines and ratings with the November comparison.
Both replay modes match, previous D1 gap results unchanged. 1,637 passed,
78 skipped, 479 subtests passed. 32 automatic changes after human priority.
No inference, new ratings, database access or upload.

2026-12-17 — Offline inventory screen, 13 new TDD cases. Processed 63,873
spaCy snippets and matched all 1,000 historical support counts. Replayed
28,145 decisions twice and independently verified 9,419 Score candidates.
No overlap with archived Score, 249 residual spelling alerts. 1,650 tests
passed, 78 skipped, 479 subtests passed. No LLM, DB, upload or new ratings.
Included #113 history missing from the #102 branch.

2026-12-18 — Nemotron Decision pilot. Waited for the image renderer, adjusted
physical batch after rejection, collected and verified 200 sequential Score
responses, then unloaded the temporary model. Offline replay byte-identical.
1,652 tests passed, 78 skipped, 479 subtests passed. No DB or score writes.

2026-12-18 — Paired Nemotron definition and diacritic comparison on 150/50.
478 sequential calls, 322 reuses, 800 decisions. Verified private request
identity, timing and byte-identical offline replay. Original 14/9 severe,
POS only 24/12, spelling 15/14, both 33/18. Model unloaded. No DB access.
1,655 passed, 78 skipped, 479 subtests passed.

2026-12-18 — Offline cross-page dictionary audit, 61 then 8,132. Verified
12,728 cache hashes, 117 HTML snapshots and LOC. 14 reviewed forms with
support, 550 candidates matching observed POS. Two runs agree on every
form and source record after ordering. Private CSVs under build/d1/lexical-audit-2026-12-18/verified.
1,659 tests passed, 78 skipped, 479 subtests passed. No LLM or database.

### 2026-12-18 — Exact lexical index

TDD on private CSV exports. Reused the source audit parser, preserved
original LOC codes and quarantined conflicting keys. Verified source and
parent joins and the recovered set. 1,223/1,287 retained and 550/550
integrated, 1,770 total with explicit noun gender agreement. Offline
checks passed (1,670 tests, 479 subtests, 78 skipped). No inference,
score edits or database access.

### 2026-12-18 — Post-restart paired input check

Verified PR #117 and pilot file hashes. Prepared 14 private request pairs
in build/d1/nemotron-pairs-2026-12-18/paired (5 pilot, 9 selected).
All controls match the original archived payloads and only senses change.
100 senses, including 39 for masă. Check context capacity before inference.
Partial coverage for mormăit and tifos. No model calls or DB operations.

### 2026-12-18 — Nemotron recovered senses

One pre-inference size rejection followed by 14 serial responses. Verified
all 28 native medians against raw distributions and regenerated the paired
inputs byte for byte. Severe 1 → 1, exact 8 → 10. Restored unloaded model
state. No score or database writes. See the recovered-senses report.

### 2026-12-18 — Offline paired definition effect

Joined 139 initial and 14 recovered forms. Recomputed 306 medians from
probabilities and reproduced the report byte for byte. Definitions reduced
severe errors 21 → 11 on 132 pilot forms and 6 → 3 on 21 selected forms.
Blocking large drops would give 22 and 6. No inference or DB access.

### 2026-12-18 — Exact frequency and competing spelling simulation

Checked 153 paired forms against local wordfreq, regenerated alternative
counts and reproduced both result CSVs. Independently checked 81 rows.
The 4 → 3 union avoids four severe misses on the pilot and none on the
selected sample. Extending to larger drops loses ten useful fixes.
Offline suite passed (1,670 tests, 479 subtests, 78 skipped). No model
calls, scoring changes or database access.

### 2026-12-18 — Offline inventory demand for 4 → 3

Reconciled the #117 merge tree with main. Rebuilt lexical coverage for
75,147 forms and verified 692 private responses. All 9,945 unprotected
signal forms with lexical support lack both arms, including the 1,770
strict subset. Independently checked IDs, spelling alternatives and the
missing set. CSV replay identical. 1,672 tests and 479 subtests passed,
78 skipped. No inference, score edits or DB access.

### 2026-12-18 — Private strict Nemotron input preflight

Confirmed #118 in main. Prepared 1,770 pairs and verified all request
hashes, links and control differences. Held iest and mula. Regenerated
byte-identical private outputs. Vocabulary-only counts calibrated against
692 archived requests. 1,677 tests and 479 subtests passed, 78 skipped.
No inference, score edits or DB access.

### 2026-12-18 — Strict Nemotron campaign

Ten longest requests verified and reused. Completed 1,768 defined calls
and 509 conditional controls. Verified 362 transitions, no overlap and
identical offline replay. 1,686 tests and 479 subtests passed, 78 skipped.
No DB access or score writes. Restored unloaded model state.

### 2026-12-18 — Strict simulation

Verified #120 in main. Replayed 2,277 records and checked 3,536 snippets
offline. Guarding 362 forms leaves all 810 large jumps. Flagged 120 for
diagnostics. Repeated CSV export byte-identical. 1,696 tests passed,
479 subtests passed, 78 skipped. No LLM, DB access or score writes.

### 2026-12-18 — Documentary audit of 50 native 4 → 1 differences

Read 100 saved contexts. 21 pairs share a matched sense, 4 link to
different senses, 18 have one match and 7 none. Verified document keys,
POS and sense positions, repeated private export byte for byte.
1,705 tests and 479 subtests passed, 78 skipped. No inference or DB access.

### 2026-12-18 — Blinded Nemotron sense experiment

100 sequential Choice responses in 140 s. Verified request schemas,
timestamps and raw predictions. Binary agreement 74/100. Shared sense
precision 14/23 and recall 14/21. Restored unloaded model state. Offline
replay identical after normalizing CSV endings. Final suite 1,713 passed,
479 subtests passed, 78 skipped. No DB access or score writes.

### 2026-12-18 — Offline Nemotron pair confidence

Fixed grids before replay. Independently verified all 13 rows from
#122 and #123. At .90 removed 8/9 false confirmations and lost 4/14
correct ones. At .60 removed two with no losses. Updated plan.
Offline suite 1,715 passed, 479 subtests passed, 78 skipped.
No LLM calls, database access or operational changes.

### 2026-12-18 — Context quality before 90% confidence

Fixed filters in 6f3db48, extracted 100 text-free feature rows twice
with identical bytes. Independently checked all six comparisons.
No additional false removals or correct losses at 90%. FineWeb stores
only two snippets for each of the 21 audit positives. Updated plan.
Offline suite 1,717 passed, 479 subtests passed, 78 skipped.
No LLM calls, database access or operational changes.

### 2026-12-18 — FineWeb availability for 11 missed confirmations

Matched the #125 missed set independently. Verified primary extraction
twice. All 11 have sufficient document counts, 10 have sufficient new
hosts. Minimum 17 matching new snippets. No additional text retained.
Updated plan. Offline suite 1,719 passed, 479 subtests passed, 78 skipped.
No corpus download, LLM requests or DB access.

### 2026-12-18 — Bounded FineWeb re-extraction

Replayed the original sample on 50 frozen forms, 385,836,138 payload
bytes. First 100 snippets identical. Of 1,005 extra exact snippets,
904 match POS. Nine missed positives have sufficient fresh diverse
witnesses. Repeated spaCy and report outputs identical. Offline suite
1,722 passed, 479 subtests passed, 78 skipped. Updated plan.
No LLM calls, database access or score writes.

### 2026-12-18 — Nemotron extra 81

Frozen grid f777cc7. Initial CLI batch mismatch stopped before inference.
Loaded matching batches via local API. 81 sequential calls in 107 s.
Verified disjoint times, raw replay and independent pair enumeration.
Zero recovered and eight new disagreements against the original audit,
seven requiring an original vote. Restored unloaded model state.
Offline suite 1,725 passed, 479 subtests passed, 78 skipped. No DB access.

### 2026-12-19 — Offline refusal and uncertainty audit

Replayed the original 100 occurrences. Verified AUC by independent rank
sums. Combined non-vote majority removes one false acceptance and no
supported acceptances. Updated plan. Offline checks 1,727 passed,
479 subtests passed, 78 skipped. No model requests or database access.

### 2026-12-19 — Fixed-budget Nemotron risk ranking

Froze protocol in 7464510. Five grouped folds, independent rank-sum
and budget checks. At ten slots unclear found eight false acceptances,
winner uncertainty seven and the conditional rule six. No gated pairs
affected by occurrence queues. Offline suite 1,729 passed, 479 subtests
passed, 78 skipped. Updated plan. No inference or DB access.

### 2026-12-19 — Within-group risk percentiles

Froze protocol in ba662cc. Verified 432 held-out percentiles by binary
search. Raw #130 controls reproduced. At ten slots the conditional
rule improved from six to eight findings, matching raw unclear.
No changes among gated pairs. Offline suite 1,731 passed, 479 subtests
passed, 78 skipped. Updated plan. No model calls or DB access.

### 2026-12-19 — Repeated grouped stability check

Reproduced #131 and verified 100 new partitions independently by rank
sums and binary search. At ten slots pct_oof tied unclear 61 times and
lost 39 times. Ten cutoff ties could affect yield. Updated plan.
Offline suite 1,734 passed, 479 subtests passed, 78 skipped.
No LLM requests, database access or scoring changes.

### 2026-12-19 — Independent context feasibility

Verified 321 archived reviews, document and host overlap, 156 complete
D1 distributions and no matching Nemotron Choice campaign. No independent
same-sense pair labels. Reproduced private and public projections. Initial
test run overlapped a report update. Final offline suite 1,736 passed,
479 subtests passed, 78 skipped. No new judgments, LLM or database access.

### 2026-12-19 — Frozen prioritization transfer to D1

Verified 606 percentiles and all 72 budget rows independently. Winner
uncertainty captured 3/14 and 4/11 false acceptances at ten slots,
versus 2/14 and 2/11 for unclear. No positive vote reached 90%.
Offline suite 1,738 passed, 479 subtests passed, 78 skipped. Updated
plan. No new judgments, LLM requests or DB access.

### 2026-12-19 — Matched Nemotron and D1 transfer

Frozen requests in 4da5e9c. First 20 at 4096, one HTTP 400, remaining
136 at 8192. 156 sequential responses, no overlaps, 692 s elapsed.
Restored unloaded state. Verified raw replay and independently recomputed
agreement of 134/156 and 103/120 versus D1 103/156 and 75/120.
Offline suite 1,740 passed, 479 subtests passed, 78 skipped. No DB access.

### 2026-12-19 — Nemotron strong acceptance audit after #135

Replayed 156 predictions offline. Verified all 69 strong votes against
private requests and snippets, with byte-identical public CSVs. Seven
rejections cite incoherence, four share a host. No spelling or explicit
POS/number veto among them. No new ratings, model calls or DB access.
Offline checks 1,741 passed, 479 subtests passed, 78 skipped.

### 2026-12-20 — Coherence replay and offline Nemotron staging

Verified #136 at 9cb6172. Fixed filters before replay. Both strong errors
caught came from the dominant host. Reproduced public signals from private
text. Verified 74,516 staged requests and 430 archived responses, protected
200 forms and held mânca for POS. Vocabulary only. No inference, new labels
or DB access. Offline checks 1,744 passed, 479 subtests passed, 78 skipped.

### 2026-12-20 — Serial Nemotron pilot after #137

Started from 8c2b43f. Test-first POS reconciliation, recovery, manifest
selection and exclusive lock. Froze 74,517 requests at 92a0698. Ran ten
serial native calls in 11.602 s, restored empty model state and reproduced
scores.csv offline. No DB access. 1,749 tests and 479 subtests passed,
78 skipped. Full run remains pending.

## 2026-12-22 — Guarded Nemotron batch

Held 55 forms across 58 IDs. Replayed 3,896 proposed changes and their
inverse against 77,698 archived rows. Legacy anchor thresholds fail.
Live read-only preflight blocked by inactive project. No application or
model calls. Decision recorded in the guarded batch research folder.

## 2026-12-22 · Nemotron acceptance proposal after reactivation

Dedicated READ ONLY preflight passed all 25 checks at 14:56 UTC.
All 77,698 rows matched November 7. Offline replay and inverse verified
3,896 ID changes. Proposed one-batch L2–L5 policy. Anchor failures
unchanged, approval pending, application blocked. No DB writes or LLM calls.

## 2026-12-22 · Approved Nemotron executor and isolated rollback

Pinned approval and reused the automatic transaction protocol. TDD exposed
a snapshot path collision in preview. Added independent validation.
OrioleDB 1.8 restored all 77,698 scores after 3,896 changes. Exercised
ledger failure, missing receipt, revision drift, retries and blocked
reapply. No project connection, production changes or model calls.

## 2026-12-22 · Transactional Nemotron production adapter

Started from merged #139. Added offline package and deployment verification,
dedicated service binding and locked pre/post checks. TDD exposed column
grants invisible to table checks. Local TLS OrioleDB with a restricted role
rejected drift including a late ledger mutation. Verified 3,896 changes and
77,698 restored scores. 103 targeted tests, 73 subtests and 7 integration
checks passed. Production operations disabled. No project connection or LLM.

## 2026-12-22 · Extended Supabase preflight after #140

At 16:03:27 UTC the dedicated read-only transaction passed the merged
adapter checks, including column grants and delegation. ROLLBACK.
Exact snapshot and prior receipt, no Nemotron receipt. Regenerated the
package byte for byte and verified 3,896 changes and inverse offline.
Seven executor tests passed. No DB writes, LLM calls or action enablement.

## 2026-12-22 · One-time production apply after explicit owner authorization

Repeated read-only checks at 16:35:58 UTC, then committed 3,896 changes
and the automatic receipt. Independent read at 16:36:35 UTC verified all
77,698 rows, receipt and revisions. Private evidence retained under
build/d1/nemotron-batch-2026-12-22/production-2026-12-22/post-0vepmy9j.
No persistent authorization, rollback or model calls.

## 2026-12-22 · Offline final comparison on 150/50

Verified references and archived predictions before overrides. Separated
OOF, experiment and fitted baselines. Corrected-evidence Qwen covers 162.
Final policy avoided eight severe errors and added zero vs OOF. All four
outputs reproduced byte for byte. No model calls, database access or new ratings.

## 2026-12-22 · Offline competitor and fallback audit

Compared nine signals across 16 frequency-bearing competitors and 34
fallback forms lacking eligible senses. Rechecked metrics and replayed
all outputs byte for byte. Exploratory 16→12 severe errors on 200, with
only ten affected controls. Keep production unchanged. No DB or model calls.

## 2026-12-22 · Offline evidence audit on 1,800 exposed forms

Replayed selection and tagged 3,679 archived occurrences locally. Verified
831 two-host lemma/POS matches, 23 shared candidate sets, 52 ambiguity
flags and 168 possible participles. Checked all 761 conservative fallback
cache keys. Only four pages present. Replayed CSV and hashes byte for byte.
No new evaluations, LLM requests, database access or score changes.

## 2026-12-23 · Public dictionary recovery and two-document replay

Parsed the pinned dexonline archive as data. 740/761 have standalone
definitions, 729 share candidates across both documents, three more
match phrases only. Checked 1,726 paths and all form summaries. Full
replay matched CSVs byte for byte. No ratings, LLM or database operations.

## 2026-12-23 · Paired lexical controls on 150/50

Replayed the public archive and 321 archived snippets. Unique-candidate
4→3 fixed three severe errors and introduced one on the risk set. Multiple
candidates changed no severe errors. One overlapping phrase. Full replay
matched CSVs byte for byte and the 761-form regression passed. No new
ratings, LLM or database operations.

## 2026-12-23 · Corpus and lexical sensitivity

Replayed the 12 lexical proposals and two additional corpus-only forms.
Combined occurrence and quality checks gave 9/150 and 3/50 severe errors,
9/150 and 6/50 after withholding proposals with prior rejections. Checked
all policy deltas and reproduced CSVs offline. No ratings, LLM or DB.

## 2026-12-23 · Additional context search

Checked all 70,781 archived FineWeb windows against checkpoint witnesses.
Five additional documents, no shared candidate on two fresh hosts. Holding
other decisions fixed gave 9/150 and 6/50 severe errors. Replayed all CSVs
byte for byte. No new ratings, downloads, LLM or database operations.

## 2026-12-23 · FineWeb five-form reextraction

Seed binding tested red then green. Two sequential 100k samples charged
870492442 bytes including reserves. Four pairs replicated morphologically
on new hosts. Descojit had no new document. Simulated 9/150 and 3/50.
69 focused tests and 27 subtests passed. Offline replay byte-identical.
No new ratings, LLM or database operations.

## 2026-12-23 · Offline syntax replay

Parsed 315 saved occurrences. New-host shared candidates fell from four
forms to one under positive syntax. Severe errors moved from 9/3 to 9/5.
38 focused tests passed, replay identical. No downloads, new judgments,
LLM or database operations.

## 2026-12-23 · Paired syntax filters on 321 audited fragments

335 offsets, 242/79 fragments. Strict removed 2/6 false accepts and lost
13/3 eligible vs prose. Isolated conflict removed one false on 50.
38 focused tests passed. Byte-identical 761, 200, five-form, agreement
and new syntax replays. No new judgments, LLM or database operations.

## 2026-12-23 · Agreement conflicts on 1,800 forms

Replayed 3,679 archived occurrences. Lexical pairs 755 → 740, prose
514 → 503. All losses on recovered adjectives and nouns. No new
judgments, LLM or database operations. 38 focused tests passed,
inventory extraction and paired replay byte-identical.

## 2026-12-23 · Exact dexonline agreement replay

18 conflicts across 15 forms. Two clear article mismatches, four forms
with parser errors, two rule scope issues and seven unresolved. Compared
both tokens and retained lexical IDs. 38 focused tests passed. Replays
of pairs, inflections, comparison and inventory participles identical.
No new evaluations, LLM or database operations.

## 2026-12-23 · Global post-apply audit

Verified 77,698 IDs and 75,147 forms offline. Replayed controls and
aggregate CSVs identically. 9/150 and 7/50 severe errors without human
overrides. Identified 618 and 19 research candidates. No new judgments,
LLM or DB access. Suspended syntax work.

## 2026-12-23 · Frequency threshold sensitivity

Replayed the global snapshot and nine 4→3 variants on both baselines.
FineWeb ≥1 ppm removed three severe errors on 50, none on 150.
1,605 exposed after holds. CSV replay identical, lint clean.
No new ratings, model calls or database operations.

## 2026-12-23 · FineWeb 1,605 archived level-5 risk

428 forms covered, 45 alerts, 1,177 unknown. Verified 556 archived
Nemotron responses plus GPT/D1 comparisons. Six of 15 true fives missed
in the separate 60-control replay. Five CSVs reproduced identically.
No new evaluations, inference or database access.

## 2026-12-23 · Spelling sensitivity and PR preparation

Verified three protected fives in the applied snapshot. Replayed
19 candidates at 10×, tested 5× and 20×. The +2 option introduces
a severe error on as at 5×. Local CSV replays identical. Offline
suite 1,788 passed, 85 skipped, 479 subtests. No DB or model calls.

## 2026-12-23 · Freeze development and holdout packs

Built 1,000 + 500 exact spellings in separate private packs. Audited
33 historical sources. Replayed byte-identically with a different
Python hash seed. Four protocol tests and 1,788 suite tests passed,
85 skipped, 479 subtests. No inference, human ratings or DB access.

## 2026-12-23 · Independent panel executor and minimal review

TDD at the agreed execution and browser boundaries. GPT catalog/login
checked. Muse installed, Qwen missing. Synthetic interruption and replay
passed after fixing completed campaign reopens. Chromium 360×640 passed.
12 focused tests, 1,788 suite tests, 479 subtests passed, 85 skipped.
No model inference, loading, database access or deployment.

### 2026-12-23 · Panel v1.1
Replaced missing Qwen before collection. Verified local catalog and login.
TDD for native Nemotron score and separate GPT–Muse agreement. 14 focused
tests passed. Replayed 3,000 synthetic votes across interruption. No DB or inference.

### 2026-12-23 · GPT selection history
Checked local catalog and historical reports. Sol 6.1 scored rarity, Luna 6 tested sense compatibility. No direct comparison found. Config unchanged.

### 2026-12-23 · Panel v1.2
Cost constraint. Configured GPT-6 Luna low only. Offline CLI regression red then green. 15 focused tests and catalog check passed. No inference or DB.

## 2026-12-26 · LOC6 incremental rehearsal

TDD on active export, insertion provenance, CSV resumption, quality refusal,
partial approval and rollback. Rebuilt 77,698 saved IDs on disposable PG16.
No old-row drift. 9,641 added, 228 retired, 941 observed frequencies, 8,700
fallback 4s. Both quality audits block. See docs/LOC6.md. 1,799 passed and
85 conditional tests skipped locally. No live DB or inference.

## 2026-12-26 · Nemotron LOC6 offline preparation

Nine TDD cases. Verified 9,641 native Score payloads, max 296 tokens.
Blind panel 251 IDs, zero folded overlap with the guarded archive.
Disposable simulated interruption after 1,000 then complete replay identical.
Local check 1,797 passed, 96 optional skips. No model calls or database access.
