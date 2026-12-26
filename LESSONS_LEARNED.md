# Lessons Learned

> This file is maintained by AI agents working on this project.
> It captures validated, reusable insights discovered during development.
> **Read this file at the start of every task. Update it at the end of every iteration.**

## How to Use This File

### Reading (Start of Every Task)
Before starting any work, read this file to avoid repeating known mistakes
and to leverage proven approaches.

### Writing (End of Every Iteration)
After completing a task or iteration, evaluate whether any new insight was
gained that would be valuable for future sessions. If yes, add it to the
appropriate category below.

### Promotion from Iteration Log
Patterns that appear 2+ times in `ITERATION_LOG.md` should be promoted
here as a validated lesson.

### Pruning
If a lesson becomes obsolete (e.g., a dependency was removed, an API changed),
move it to the Archive section at the bottom with a date and reason.

---

## Architecture & Design Decisions

<!-- Insights about system design, patterns that work/don't work in this codebase -->
<!-- Format: **[YYYY-MM-DD]** Brief title — Explanation -->
**[2026-02-14]** Classifier/consumer boundary must stay explicit — `rarity-classificator` owns pipeline runtime and artifacts; downstream apps only consume `words.rarity_level`.
**[2026-02-14]** CSV-first orchestration is a reliability feature — reproducible step artifacts plus checkpoints are required for multi-hour recovery and auditability.

## Code Patterns & Pitfalls

**[2026-09-13]** Dry-run CSV previews need real CSV escaping too. Use `csv.writer`;
round-trip comma, quote and newline fields with `csv.reader`, while asserting no file writes.

<!-- Language/framework-specific gotchas discovered in this project -->
<!-- Format: **[YYYY-MM-DD]** Brief title — Explanation -->
**[2026-02-14]** Step5 id domain must remain batch-local — selection output must use only `local_id` in `1..N`; mixing in `word_id` or allowing `0` creates silent corruption risk.
**[2026-02-14]** Prompt/parser contract drift causes hard failures — exact-count semantics and id rules must match verbatim between prompt text and parser validation.
**[2026-02-14]** Prompt wording is a behavior contract — small phrasing edits can materially shift L1 composition; treat prompt files as versioned assets.
**[2026-02-14]** Strict parsing beats permissive autofill — long rebalance campaigns are safer when malformed LM selections fail fast instead of being auto-completed.
**[2026-05-10]** Selected-word-id mode must stay local-id only — accepting word text or 0-based positional fallbacks can silently corrupt batch-local selection contracts.
**[2026-05-11]** Duplicate selected local IDs must be rejected — deduping them can make an invalid LM response appear to satisfy exact-count checks while violating uniqueness.
**[2026-05-11]** Normalization boundaries need mixed-shape coverage — when a parser accepts ints, strings, and dicts for the same contract field, add tests that mix shapes so duplicate detection exercises the shared normalization path.
**[2026-05-11]** Numeric-string local_id aliases matter — selection parsers should treat "1" and 1 as the same local id when enforcing uniqueness.
**[2026-05-12]** Selected-word-id schema and parser must stay in lockstep — request-building should enforce the same exact-count local-id contract as the parser, so model-side JSON Schema cannot drift from runtime validation.
**[2026-05-12]** Selected-word-id schema should reject impossible counts — if the requested exact count exceeds the batch size, fail fast instead of emitting a schema the model cannot satisfy.
**[2026-05-14]** Selected-word-id request building must reject impossible exact counts before any response-format branching — the request builder should fail on `expected_items <= 0` and on counts larger than the batch, even when JSON schema is disabled, so prompt generation never advertises an impossible selection contract.
**[2026-05-14]** Selection repair prompts must restate the same strict batch-local contract — recovery wording should repeat exact-count `local_id` `1..N`, uniqueness, no `0`, and no `word_id` fallback so repair mode cannot drift from parser rules.
**[2026-02-14]** Deterministic decode profiles improve JSON stability — lower-variance decoding (for example `temperature=0`) reduces structured-output breakage.


## Testing & Quality

**[2026-10-15]** Exercise real producer/consumer boundaries — WordStore yields BaseWordRow, and Step3/Step5 preserve source level columns alongside final_level. Tuple-only mocks and isolated helpers hid broken exports, successful scoring calls and audited pipeline artifacts; smoke tests should use real internal collaborators and mock DB/LM I/O.
**[2026-10-15]** Duplicate test-class declarations silently remove coverage — an empty second TestStep4Upload replaced nine integration tests. Keep Ruff F811 enabled and verify collection of critical gate tests; a passing suite cannot detect tests it never discovers.
**[2026-10-15]** Forced rescoring needs atomic replacement per batch — appending an existing word ID poisons strict CSV loading before final merge. Persist complete replacement snapshots after each successful forced batch so interruptions retain unique readable rows, including failed/unprocessed/unrelated records.

**[2026-09-29]** Use `python scripts/check.py` for complete verification. The old
unittest-only command silently skipped function-style tests. CI and local gates
must call the project entrypoint, which runs Ruff then pytest (both test styles).

**[2026-09-29]** Fuzzy word identity requires full normalized edit distance.
Prefix-only acceptance introduced as "verification hygiene" matched unrelated
words and could assign one word's score to another pending row. Preserve the
original two-edit limit; test the parser consumer as well as matcher parity.
Do not encode a discovered inconsistency as a desired behavior assertion.

**[2026-09-25]** Quality-gate integration fixtures must satisfy earlier campaign
validation. Use isolated CSVs and the real repository/audit; stub the LM boundary,
not the gate. Check independent Jaccard and anchor failures, and prove the tests
reject a counterexample that ignores a failed audit.

<!-- What breaks, what's flaky, what testing strategies work here -->
<!-- Format: **[YYYY-MM-DD]** Brief title — Explanation -->
**[2026-02-14]** Histogram fit is insufficient as a release gate — upload candidates need semantic checks (L1 Jaccard plus anchor precision/recall), not just target distribution match.
**[2026-02-14]** Anchor coverage must grow over time — small anchor sets are only seed protection and should be curated/expanded to keep precision-recall gates meaningful.
**[2026-02-15]** Add a fast distribution check before deep audits — `classificator rarity-distribution` gives immediate sanity checks on level skew before running heavier quality gates.
**[2026-02-15]** L1 quality needs a human loop on weakest-confidence items — use `review-low-confidence --only-levels 1` plus `l1-review-check` thresholds as an ongoing gate.
**[2026-02-20]** Recovery uploads need goal-aligned reference gating — when DB is reset or intentionally diverged, strict Jaccard/anchor thresholds against stale reference snapshots can block valid restores; confirm/refresh reference policy before running mandatory gates.

## Performance & Infrastructure

**[2026-10-16]** DEX cache records can contain complete HTML pages — extract definition spans one file at a time; never retain the full cache or count navigation text as lexical evidence. Observed local rebus cache: roughly 1.3 GB across 12,728 records.
**[2026-10-16]** Retry projection cadence must count committed attempts — replacing existing IDs does not change record count. A modulo check on total record count can turn batched CSV projection into one full rewrite per retry.

<!-- Deployment quirks, scaling lessons, CI/CD gotchas -->
<!-- Format: **[YYYY-MM-DD]** Brief title — Explanation -->
**[2026-02-14]** Local model instability requires bounded recovery tactics — retries, partial salvage, and capped batch splitting are necessary for predictable throughput.
**[2026-02-14]** Pair-level rebalance works better with stratified source mixing — mixed batches from both source levels reduce unstable transitions.
**[2026-05-19]** PR branches need at least one workflow-backed check for compound gate — If a repo opens PRs but has no `.github/workflows` entry, GitHub returns an empty status rollup and compound gate reports checks as unknown.

## Dependencies & External Services

<!-- Version constraints, API quirks, integration lessons -->
<!-- Format: **[YYYY-MM-DD]** Brief title — Explanation -->
**[2026-02-14]** Upload default should stay partial — only rows present in candidate CSV should update by default; `full-fallback` is an explicit exception mode.

## Process & Workflow

**[2026-10-15]** Push new PR branches with explicit destinations — a source-only push followed the existing main upstream and updated main. Use `refs/heads/<branch>:refs/heads/<branch>`, set the matching upstream, and verify remote heads. If correcting an accidental update, preserve the commit first; respect protected-branch rules and use a normal revert when force rollback is prohibited.

<!-- What makes iterations smoother, communication patterns, PR conventions -->
<!-- Format: **[YYYY-MM-DD]** Brief title — Explanation -->
**[2026-02-15]** Keep one lessons source of truth — maintain lessons only in root `LESSONS_LEARNED.md` to prevent drift between duplicated files.
**[2026-02-15]** Prefer structured per-batch logs for long rebalances — progress JSONL with picked words and counters is easier to monitor and audit than stdout-only output.
**[2026-05-13]** Mirror strict Step5 rules in README quickstarts — The first runnable example should repeat the batch-local `local_id` contract (`1..N`, exact-count, unique, no `0`, no word-id fallback) so quickstart readers do not miss the parser boundary.
**[2026-05-14]** CLI help/docstring edits need import smoke checks — escaped quote corruption can break Python modules, so run a focused import or unit test after text-only source edits.
**[2026-05-15]** argparse help output wraps long descriptions — help assertions should use stable substrings, not one exact wrapped line.
**[2026-05-15]** Selected-word-id parsers must reject out-of-range ids — silently skipping extra local ids can let malformed LM output satisfy the exact-count check while still violating the batch-local contract.
**[2026-05-15]** Argparse subcommand aliases need description, not just help, for detailed alias output — `help=` shows in the parent command listing, while `description=` is what surfaces in the alias subcommand's own `format_help()` output.
**[2026-05-16]** Recovery affordances should live in parser descriptions, not only shell comments — if a subcommand exposes a recovery flag like `--include-undecided`, put the reminder in `description=` so the alias's own help surfaces it too.

**[2026-05-16]** Queue recovery affordances belong next to the command — Review flows are easier to rediscover when `--include-undecided` is shown beside the `review-low-confidence` example instead of only being described in the label legend.

---

## Archive

<!-- Lessons that are no longer applicable. Keep for historical context. -->
<!-- Format: **[YYYY-MM-DD] Archived [YYYY-MM-DD]** Title — Reason for archival -->

**[2026-10-21]** Corpus identity is part of evaluation validation — a matching CSV
hash alone does not establish Romanian wordfreq or the intended rebus corpus.
Validate language/package/versioned policy and source-ledger hashes; pin extractor
code. Exclude pilot/collision pages from dictionary token counts to reduce self-entry
contamination. Dictionary coverage is not familiarity: this pilot's rebus corpus
observed29/37 forms but none of the4 rated5; report paired coverage and missingness.

**[2026-10-23]** Blind review means removing predictions from the public payload —
CSS-hidden panels still expose estimates. Publish only lexical fields, use a new
pack-bound storage namespace, preserve old labels/events, and freeze predictions
outside the web root before annotation. Rebuild shared dictionary frequencies
excluding both development and held-out target pages before fitting thresholds.

**[2026-10-23]** Preparing an independent batch does not authorize more user
annotation workload — the user explicitly declined after150 pilot forms. Reuse
existing labels with rubric/provenance strata and internal validation; keep new
unlabelled forms optional. Never invent independent gold from assistant estimates.

**[2026-10-23]** Coverage-conditioned baselines matter — missing frequencies are
concentrated among rare forms. Compare each frequency method with a median fitted
on the same observed training labels, excluding the held-out label, alongside a
global median. Validated here: rebus matched26 CV MAE0.500 equals the source-matched
constant1 baseline, despite beating the global-median0.808. Always report per-level
coverage and rare-word abstentions; pooled MAE alone can hide this selection effect.

**[2026-10-23]** initial_level is not necessarily a blind first response — in this
pilot it equals the first round's FINAL labels150, including post-AI revisions.
Use immutable labels-first-independent149 for exposure sensitivity and refit
learned baselines on those labels when comparing to saved AI. Keep latest mixed
150, original-final150, and first-independent149 as distinct named experiments.


**[2026-10-24]** Full coverage is an operational requirement — user requires a
score for every form. Exclude abstaining methods from the primary comparison;
conditional MAE on101/150 cannot outrank a complete150-score method. Evaluate an
explicit fold-trained fallback on all forms, keep raw coverage as diagnostics,
and retain support/route provenance. Missing-group medians learn pilot composition,
not lexical truth; compare large errors and clarified-label strata as well as MAE.


**[2026-10-24]** Group-held-out stability needs an affected-form denominator —
only16 of150 pilot forms belong to the8 declared pair groups;134 singleton folds
are identical to LOO by construction. Report grouped subsets and unique training
exclusion counts, not just a stable aggregate. Source-presence controls distinguish
frequency magnitude from corpus coverage; here two presence bits match Ridge on
first-independent149. Shared prefixes are not verified lexical families.


**[2026-10-24]** Bind complete-scorer evidence to the exact inventory — a valid
subset frequency file cannot distinguish genuinely missing words from unqueried
ones. Validate inventory hash/count, export hash/count, lookup policy and corpus
identity before fallback. Full export exposed85.06% missing rows versus32.67% in
pilot; all missing→4 and positive-frequency floor above rare boundaries yields
zero5. Coverage100% is an operational guarantee, not evidence of discrimination.


**[2026-10-24]** Dictionary source coverage is not sense validity — local cache
keys fold diacritics; exact query/status or a lemma witness still does not establish
all valid senses. Whole-page usage regexes match navigation; definition-local tags
can qualify synonyms/variants. Audit confirms even human2 forms have obsolete/
regional page hints. Prior review raw snapshots cover all49 missing-wordfreq pilot
forms, but assistant-authored, label-exposed contexts are not independent features.
Never infer5 from dictionary absence, selection flags or an unscoped obsolete tag.

**[2026-10-25]** Structured lexical alignment needs explicit inflections and inherited
scope — DEX headings may have multiple POS blocks and inflected alternatives;
lexemeName includes superscript/POS text. Match literal heading/explicit alternatives,
inherit parent meaning tags, exclude examples/etymology, and retain nearby-lemma
redirects as unresolved. Raw snapshots covered49 pilot tail forms, but only42
passed source-bounded exact-form/POS alignment. More source files do not imply more
verified meanings. A small latest-label gain that reverses on first-independent
ratings does not justify replacing a frozen fallback.

**[2026-10-25]** Exact heading match still needs grammatical scope — ițar's trousers
sense is explicitly plural-only and cannot witness singular ițar. Keep literal noun
plural alternatives and invariant forms; a child singular restriction can override
a parent plural restriction. Nonexclusive “mai ales la plural” is not exclusion.
Validated against local source records and public CSV regression tests;19 exported
sense records corrected. Corpus-derived mention counts also need a versioned
sidecar and derivation checks, not only a projected CSV hash.


**[2026-10-25]** Verify corpus access and licence at the actual release/file layer —
a dataset badge may cover metadata only (OSCAR), an API licence need not establish
archive terms (Leipzig), and a language project may be absent from full releases
(ParlaMint-RO). Anonymous range probes establish availability, not inventory coverage.
Web corpus prefixes can be old; freeze balanced sampling and byte budgets. Missing
in a bounded sample is not evidence for level5, and Common Crawl derivatives are
not automatically independent of wordfreq's Romanian OSCAR source.


**[2026-10-27]** Streaming Requests can still consume redirect bodies —
Session.get(stream=True,allow_redirects=False) prepares Response.next by draining
the redirect payload. A hard transfer cap needs headers-first transport (here
HTTPAdapter.send) and bounded caller-owned reads; regression tests must exercise
real Requests response/redirect behavior, not only a fake get method. Reserve
uncertain work before execution. Bind/hash checkpoints and invalidate provisional
manifests before rebuilding projections after a disk pause.


**[2026-10-27]** Multiple hosts are not independent lexical attestations — the
bounded FineWeb2 audit found copied passages, keyword lists and commercial names
on unrelated hosts. A recent crawl can contain a much older publication. Preserve
raw frequency support separately from source-quality and valid-sense evidence.
In this pilot,24/49 tail forms were observed but only8 met5/3/2support andnonewas
level5; no foldmetminimum10trainingrows. An unchanged gatedbaseline is not an
evaluated learnedfallback or proof of4/5discrimination.


**[2026-10-28]** Published frequency-list totals are source-specific — CoRoLa's
complete lowercase word-form list sums to637,764,339 counted letter-only tokens;
the project-level “over1billion” figure is not its normalization denominator.
Use the downloaded list sum, preserve source filters and orthographic distinctions.
Observed/support coverage and scoring coverage differ: CoRoLa supplied35eligible
pilot tail forms, yet its fitted fallback worsened severe errors in all3labelviews.
A one-point historical total-error gain does not pass a severe-error promotion gate.


**[2026-10-28]** Case-preserving counts diagnose ambiguity, not a name filter —
local CoRoLa audit found1427/1532carter and844/853dorian occurrences with uppercase,
with person-name uses in saved FineWeb snippets; those snippets cannot establish
CoRoLa/wordfreq name fractions. Hipochinezie is10/12capitalized, so blanket filtering
would also remove supported rare terms. Published case/lowercase lists can have
slightly different totals even when every audited target reconciles; keep separate
member denominators. Explicit variant witnesses may exist outside a main dictionary
heading (antereu/sezisa/ata); preserve the variant's POS and source scope, never
transfer frequency or familiarity from the linked lemma automatically.


**[2026-10-28]** Bound lexical variants to their own source and grammar — target
POS/gender can differ from the main heading (ata feminine, atu neuter). Require
matching dictionary provenance before inheriting structured senses; a supported
relation alone does not establish all senses. Raw numbered meanings can carry their
own conflicting POS: retain them unresolved, never overwrite the conflict silently.
Clip structural clause delimiters before checking trailing prose: real HTML can put
`] – Din` in one text node. Public CSV regressions plus real-source replay caught
both issues; protect scores/labels with hashes during evidence-only repairs.

**[2026-10-29]** Advertised Graphify tools can fail at the service boundary with
`Unknown tool`; this is neither an empty index nor a missing local executable.
The installed connector targets hosted api.graphify.com/mcp. Check repository/index
freshness once connected; distinguish a bounded hosted subgraph from a local AST
fallback. Local import maps locate inspection/test candidates, not runtime calls or
coverage. A newer installed decision model can reuse the generic adapter; change
explicit invocation and campaign identity, preserve old scores, and test compatibility
without claiming that inventory recognition proves inference quality.


**[2026-10-29]** Local Graphify CLI is independent of the hosted plugin — user
checkout ~/git/graphify supports extract --code-only and cluster-only --no-label.
Set GRAPHIFY_BACKEND=none, use its frozen uv.lock in an isolated runtime, import
from that checkout and preserve source/tool/hash receipts. No Homebrew, LLM key,
model loading or broad skill/hook installer is required for this structural graph.
EXTRACTED/INFERRED relations and zero-symbol files remain coverage caveats.


**[2026-10-30]** Exact-query cache availability is not usable semantic coverage.
For the new1000 sample,137 exact-query sources yielded130 forms with usable contexts;
62 available cache files belonged to another spelling and were excluded. Preserve
all inventory/POS IDs, report source absence separately from unresolved meanings, and
never treat complete LOC-POS coverage as exhaustive senses or calibrated confidence.
An audit manifest must require provenance sections/revisions; silently defaulting
missing input hashes to an empty map can make an unverified export look verified.


**[2026-10-30]** A label-free schema does not make meaning prose reviewer-free.
The frozen form contract held218 curated contexts omitted by the older dictionary
projection; five meanings also contained evaluator instructions. Merge all available
contexts systematically, retain every POS/restriction, and use an explicit complete
lexical projection with original-text checks and provenance for prose cleanup.
Do not strip legitimate regional/historical qualifiers. Curated contexts may be
label-exposed even when no numeric score enters the model; source fidelity is not
independence. Preserve the initial arm when correcting evidence after results.

**[2026-10-30]** Compare review budgets as fractions of the full population:
top5 in each of five folds is25/150=16.7%, not50/1000=5%. Freeze matched top8/150
before results and label the larger queue secondary. Backend-advertised reasoning
values may differ from Chat Completions values: Qwen Splash rejected off but accepted
none. Probe the actual transport synthetically before lexical collection; retain
failed preflight and pin the accepted options without fabricating confidence.


**[2026-10-31]** A Codex CLI probe is not a bare API model request. With existing
ChatGPT authentication, fresh ephemeral sessions can reuse a frozen lexical CSV,
but generic managed instructions/tools may remain despite local feature toggles.
Inspect assembled context, omit project history/labels, and report requested/configured
identity when events do not attest the served model. Zero observed tool calls does
not prove tool unavailability. Native event parsing must quarantine unknown/tool
activity and runtime warnings, including stderr; malformed items or nonzero exit
must not mask a later tool event. Persist raw receipts before fatal propagation.
Keep this transport distinction explicit in model comparisons; do not synthesize
HTTP responses or claim calibrated confidence from strict JSON success.


**[2026-10-31]** A second judge's agreement within one level must not veto the
initial large baseline conflict. On the150 references, târfă remains a GPT error
although Qwen differs by only1. Freeze routing/ranking without labels, report misses
(carter has a small baseline–GPT gap despite both being wrong), and retain operational
versus proposed scores separately. On an unlabelled sample, disagreement counts and
model agreement are not accuracy. Missing dictionary context requires an explicit UI
state, not a model-invented sense or fabricated example; skipped cards do not trigger
a replacement round beyond the fixed human-review budget.


**[2026-10-31]** A risk-selected review changes denominators and score distributions — with baseline fallback4, requiring a gap≥2 selects GPT1/2 by construction.49/50 low GPT scores in that queue cannot demonstrate global collapse. Compare GPT/baseline on50, allthree only on12Qwen-observed rows, and retain150pilot separately. Completed50 reversed the pilot ordering (baseline13vsGPT19severe), especially without contexts; do not promote a post-hoc context gate. A saved note explicitly substituting otel→oțel supports an identity failure, whereas POS/sense gaps and rubric mismatch remain hypotheses without controlled evidence.


**[2026-10-31]** Exact dictionary headwords can have valid senses absent from the
curated tree (ceruit adjective, ozene neuter/livresc). Preserve spelling relation
and noun gender coverage in model inputs, not only external provenance; missing
POS is not an exhaustive blacklist. A numbered raw parser must reject inline sense
references such as urări (2), never export the two fragments as exact meanings.

**[2026-10-31]** Fresh paired arms need identical-input repeat controls. In the30-form
lexical repair experiment, severe errors fell4→3 only because prășit changed2→3
under identical inputs; actual evidence interventions changed no severe outcome.
Passing a non-regression gate does not establish benefit. A post-hoc context gate
improved overall review loss yet worsened reference4 errors0/9→2/9; retain class
strata and separate pilot/risk-selected denominators before recommending adoption.


**[2026-11-01]** Corpus attestation is not a lower-rarity certificate. A frozen
FineWeb2(5counts/3docs/2hosts) OR CoRoLa≥5 gate supported57/58 large GPT reductions
through CoRoLa and added zero decisions beyond lexical coverage. Overall severe
errors fell11→9 and13→10, yet reference4/5 strata worsened. Always retain rare-class
checks and ablations; do not infer sense/POS-specific familiarity from exact-form
aggregate counts or promote an aggregate gain that fails the declared criterion.


**[2026-11-01]** Human exact-form overrides must expand across all inventory/POS
IDs, while preserving diacritics and the original ID/spelling receipt. Here200
references cover233rows;117numeric changes do not imply only117reviewed rows.
A full fitted baseline export differs from historical OOF predictions; do not mix
their conflict counts. Human concordance by construction is integrity, not accuracy.

**[2026-11-01]** Compare upload quality checks with the unchanged baseline before
attributing failure to a new overlay. Both failed L1/anchor gates against the local
snapshot; human overrides improved them marginally. A128-word seed anchor list is
not exhaustive, so its precision is not lexical accuracy. Keep the gate and audit
reference/anchor semantics; never self-certify by adding candidate words to anchors.


**[2026-11-02]** Check gate feasibility before semantic diagnosis. Jaccard cannot
exceed min(C,R)/max(C,R); with972versus2500L1 IDs, .7 is impossible. A128-positive
seed divided by870predicted forms cannot reach .8 precision, even if every seed
matches. Nonmembers are unlabelled, not semantic false positives.400anchors still
cannot reach .8 here. Distinguish drift, seed recall and precision on labelled
examples; never manufacture matching anchors or relax thresholds to force PASS.

**[2026-11-02]** A filename containing current is not provenance. The February
snapshot predates saved later uploads, itself fails seed recall (19/128), and has
76severe disagreements on150existing labels versus10for the fitted baseline.
Check journal/receipts, all ID/spelling/POS identities, and form-level consistency.
Historical ID shifts must not be applied to a future live DB by assumption.


**[2026-11-02]** Validation reports need label-use metadata, not only metrics:
fit describes training performance; override agreement is integrity by construction.
A positive-only seed cannot supply semantic precision. Denominators and coverage
must accompany labelled precision:38/45baseline L1 is only45/870coverage, and a
risk-selected50may have no L1 at all (undefined, not0or100%). Both current exports
leave825L1forms unlabelled. Even perfect audit metrics must not grant upload authority.


**[2026-11-02]** Historical ID shifts are not migration rules: the fresh words table
uses233095..310792, an observed+155396from the frozen export, not the old+77698.
Join exact form/POS, verify multiplicities and scores. Duplicate row identity may
remain unknowable while the proposed score is unambiguous for every group member;
record the full equivalence group, never fabricate one-to-one provenance. Changed
multiplicity must quarantine the group, not silently pair sorted IDs.

**[2026-11-02]** A refreshed snapshot can fix Jaccard feasibility without passing
the gate: new ceiling79.319%, observed14.678%. Complete mapping is engineering
integrity, not evidence for50,889score changes. Separate165human corrections from
50,724provisional baseline changes;30,524historical5->baseline4transitions do not
supply new evidence about rare-word familiarity.


**[2026-11-02]** Human-only patches need guards beyond changed rows:165corrections
cover233reviewed rows, including68already correct. Check complete form membership,
literal ID/spelling/POS and expected scores to catch new POS/duplicates or drift.
Rollback includes only changed IDs and requires a confirmed apply receipt; matching
post-state alone proves neither execution nor absence of an intervening A→B→A edit.
Offline forward/inverse equality is data integrity, not a live execution guarantee.


**[2026-11-03]** Scoped human acceptance and operational authorization are separate
outcomes. The165-correction package passes original-label, full-candidate, inverse
and stability criteria with zero direct human–seed contradictions, yet the global
seed gate still fails. Report both; never turn audit PASS into upload permission.
Pin the original migration snapshot and complete package, not just counts; replay
raw-source lineage to reject resealed CSV edits. Reject competing score columns:
legacy quality audit prefers final_level over rarity_level, which could otherwise
make the reported metric describe a different candidate than the identity check.


**[2026-11-03]** Lost commit acknowledgement is not proof of rollback. Human-flow
fault tests cover both rolled-back and committed-but-unacknowledged transactions.
Keep a package-keyed receipt in the same transaction; retries recover it before
DML. Local files alone cannot certify DB execution. Rollback needs post-write row
versions, not only matching scores; bound32-bit xmin reuse with64-bit transaction
age and fail closed on ambiguity. These guarantees are tested with transaction
and driver doubles here; server concurrency and deployment still need integration.


**[2026-11-03]** Final verification must follow the LAST database write, including
receipt persistence. Real PostgreSQL tests found ledger triggers could mutate words
or rewrite the receipt after the initial inventory post-check. Force constraints,
then re-read inventory and receipt before commit, for both apply and rollback.
Keep this regression in the default offline suite as well as opt-in server tests.
A valid isolated-server run does not certify production triggers/RLS or power loss.

**[2026-11-03]** Match the table access method, not just PostgreSQL version.
Production17.9 uses OrioleDB1.8; SELECT xmin fails although heap17.9 integration
passes. Inspect pg_class.relam, pg_am and default_table_access_method during
preflight. A heap-only version/CAS/ABA contract cannot be promoted to OrioleDB by
removing xmin or replacing it with a score hash. Explicit revision support must
cover every writer and delete/reinsert, with real engine tests before deployment.

**[2026-11-03]** Explicit row revisions must bind both token and installation.
On OrioleDB1.8, an ALWAYS INSERT/UPDATE trigger plus private noncycling sequence
detects same-score writes and delete/reinsert from ordinary external writers.
Bind receipts to the installation UUID and recheck the contract after ledger
writes; an epoch-changing ledger trigger otherwise allowed an invalid commit.
Do not grant UPDATE on the contract just to obtain a stronger lock: ACCESS SHARE
works with SELECT-only rights. Trusted administrators must preserve sequence/epoch
history; no claim of protection against owner resets or divergent restores.

**[2026-11-03]** Dictionary reload is a package boundary, even with named INSERTs.
The local LoadDictionary tool uses explicit columns but TRUNCATE/reload restores
scores by word/type/gender, not pinned IDs. Audit column compatibility separately
from identity/history compatibility; reconcile correction packages and receipts
after reload/restore. Source inspection is not proof of all deployed writers.

**[2026-11-04]** Reproduce event-trigger ownership history in isolated fixtures.
PostgreSQL17 rejects assigning an event trigger to a non-superuser, although a
captured existing trigger can have an owner later stripped of SUPERUSER. Bootstrap
ownership with privileges, then remove them before testing the actual non-superuser
installer; do not weaken production role checks to make the fixture pass.

**[2026-11-04]** Verify read-only mode inside the actual pooler transaction.
The observed session pooler did not apply startup `options=-c default_transaction_read_only=on`:
an initial SELECT saw transaction_read_only=off. Use explicit BEGIN READ ONLY and
assert the setting in the same transaction; a DSN option is not a security boundary.


**[2026-11-04]** Verify the destination of a merged stacked PR. PR85 was already
merged into82's feature branch while81/82 remained open; merged=true did not mean
main contained it. Refresh metadata/ancestry, retarget children to the surviving
parent, compare trees, and pin the reviewed head SHA before merging.


**[2026-11-04]** Adding optional extras must update uv.lock as well as pyproject.
Pip-based CI passed while the lock omitted evaluation/frequency and `uv lock --check`
failed. Check the lock separately; regenerate without upgrading existing pins and
report that existing-environment tests do not validate every newly locked version.

**[2026-11-07]** Scale CAS by statements, not remote round trips. The human165 flow's
per-row pattern took20–22s locally for50,724automatic changes and would amplify network
latency while holding the write lock. One parameterized multi-row UPDATE preserves
ID/spelling/POS/score/revision conditions; compare returned IDs/count and roll back on
partial matches. Real OrioleDB statement-budget and partial-match tests validate this.
Keep full post-state/receipt checks and fingerprints of non-score columns; new row
revisions alone cannot reveal a trigger rewriting another column of an intended row.

**[2026-11-07]** Installation rollback does not restore sequences. An isolated DDL
hook reset the revision sequence without changing row tokens; row fingerprints and
the structural revision validator alone passed. Check sequence position against rows
before deployment and pin its before/after state in the installation receipt. A reset
requires explicit administrator reconciliation, never an automatic rewind on retry.
Lock existing installation receipts alongside the human ledger when comparing them;
a read-only digest check does not exclude concurrent writers.

**[2026-11-07]** Write libpq service files with ConfigParser's
`space_around_delimiters=False`. Its default `key = value` output was rejected by
libpq before connection; `key=value` authenticated successfully with the same
password/TLS configuration. Keep service/passfile0600 and credentials out of argv.

**[2026-11-07]** Historical-control replay needs explicit schema compatibility.
The old D1 pilot contains two `context_incomplete=true` senses; the corrected
lexical boundary intentionally rejects them. Validate every arm before loading;
use a pinned historical-only opt-in, never silently repair the control or weaken
the default. A clearer prompt and corrected evidence can worsen the model:
Score v2 yielded147/150 level3 predictions. Keep true1/true5 checks and constant3
diagnostics; a risk-selected set without true1 can hide this collapse.

**[2026-11-07]** A durable failure must also block implicit resume. Stop-on-failure
at the newly written receipt is insufficient when the next invocation skips
existing failed IDs. Check all loaded receipts before further inference;
explicit retry archives prior bytes. Comparisons must bind references/results to
the frozen inventory, or consistently truncated inputs can appear complete.

**[2026-11-08]** OOF predictions are not automatically leakage-free covariates for
another outer CV. A different row's historical OOF prediction may depend on the
current holdout's labels. Refit the entire supervised baseline within each outer
training fold, then fit calibration there; test invariance under holdout-label
changes. Baseline-only calibration is a required ablation for claimed D1 gains.

**[2026-11-08]** Positive fitted D1 coefficients do not establish operational value.
V3's combined model reduced training squared error, but changed only two outputs
by one level and corrected no severe errors. Its standalone gain on risk-selected50
reversed on pilot150, including the missing-frequency subset. Keep both cohorts,
class supports and paired introduced/avoided errors; do not promote from one slice.

**[2026-11-08]** Inspect fetch refspecs before trusting origin/main in a narrow
clone. `git fetch origin main` may update only FETCH_HEAD while origin/main stays
stale when remote.origin.fetch tracks another branch. Compare the PR base SHA and
FETCH_HEAD; explicitly fetch refs/heads/main:refs/remotes/origin/main before
ancestry/conflict checks. This caused PR90's two append-only document conflicts;
retain both histories and rerun offline checks against the actual base.

**[2026-11-08]** Relative temperature preserves the ranking of saved class
probabilities; better NLL need not improve ordinal safety. On D1 control A,
OOF150 severe errors fell43→32 while true4 worsened2→8; challenge50 NLL
worsened and `otel` became a four-level error. Keep class1/4/5, paired errors,
excess cost and the unmodified native decoder visible; never tune T on50.

**[2026-11-08]** Select calibration complexity inside each outer training fold,
including an explicit identity candidate. Pooled inner NLL must weight actual row
counts, not average unequal folds. D1 class-bias CV selected identity twice and
strong shrinkage otherwise; full150 inner NLL improved only0.000106 while outer
NLL worsened and all50 median predictions stayed native. An inner-CV winner is
not evidence of held-out improvement; persist candidate fits, IDs and losses.

**[2026-11-08]** A Bayes action for model probabilities is not guaranteed to
reduce empirical human-label errors. Fixed expected excess loss beyond±1 lowered
D1-estimated risk but increased pilot severe errors43→46; on50 it tied constant3
at6 errors with worse excess7 vs6. Keep constant3, true1/4/5, and estimated versus
observed costs separate. Full-support probabilities make action2 dominate1 and4
dominate5 for this loss; endpoint absence alone is not a decoder bug.

**[2026-11-08]** No-fit experiments should consume frozen comparison CSVs rather
than extend nested evaluator/artifact chains. Bind source hashes and exact
IDs/forms/partitions/probabilities/references, reuse the common input validator,
recompute metrics, and export only new decisions/costs plus provenance. Validate
loader extraction by byte-identical replay of historical comparison results.

## 2026-11-08 — Usage evidence: counts and context eligibility are separate

- Existing FineWeb run retains first two casefolded snippets/form, not a random
  sample; document SHA hashes full normalized document, not displayed snippet.
  Preserve a separate snippet SHA. A rejected witness cannot relabel all counts.
- CoRoLa local export has counts only: no document frequency or concordances.
  Missing source fields must remain unavailable, never fabricated zeroes.
- POS membership alone cannot establish sense agreement: review found „mai ales”
  assigned a valid but wrong noun POS, and „cât despre…” without its local sense.
  Keep semantic review judgments/provenance explicit; programmatic validation
  cannot certify semantic correctness. Frozen lexical gaps are not rarity evidence.

**[2026-11-08]** Usage-evidence ablations need a fresh matched lexical control.
Historical v2/A used different evidence; matched v2/B already had59/150 severe
errors, versus60 for the new common-instruction control. Raw corpus fields moved
28 forms toward rarer and2 toward common, improving some true5 while worsening
true1. A net severe gain can still fail the protected-class gate. Keep same-info
representation and monotonicity as hypotheses to test, not assumed fixes.

**[2026-11-08]** Omit the context addition entirely when unavailable. In the
usage experiment, all109 no-context B/C requests, distributions and decoded levels
were identical; observed changes could then be localized to real context additions.
Verify subset flags and historical controls against source artifacts separately;
a comparison CSV can have complete IDs but incorrectly supplied strata.

**[2026-11-08]** Monotonic medians can hide non-monotonic distributions. In the
12-form D1 diagnostic, all ppm synthetic medians stayed fixed while every mean
increased from10 to100ppm. Material CDF violations remained9/24 on frequency;
report CDF crossings/tails and useful sensitivity separately from weak monotonicity.
Fixed-dispersion frequency changes need a behavioral caveat, not an accuracy claim.
Same-information unit changes are not corrections without reference evidence.

**[2026-11-08]** Capture input digests before parsing, then recheck before publishing.
Hashing only after metrics are calculated can bind old metrics to new file bytes;
a filesystem-boundary mutation test reproduced it. Native campaign receipts use
rarity_level; explicit receipt-to-prediction integration tests catch schema drift.

**[2026-11-08]** An explicit unclear option does not establish reliable abstention.
D1 semantic Choice abstained260/321 times, including167/228 witnesses with local
meanings, yet accepted both otel-as-steel contexts against hotel evidence. Report
acceptance precision AND recall/coverage, plus rejected→accepted and unresolved→
accepted separately. The89.5% agreement on57 mutually decisive cases excludes
264 contexts and is not accuracy on321. Source-bounded assistant audits are not
independent human gold; do not relabel disagreements or tune a threshold and
claim validation. Separate diagnostic axes are a hypothesis, not a proven fix.

**[2026-11-08]** Fewer abstentions can mean worse semantic decisions. Separate D1
spelling/POS/sense reduced unclear260→27 but increased eligible rejections2→101;
POS alone vetoed63 eligible contexts. Report paired useful acceptance gains/losses
and false rejection, not only total agreement or accepted-set precision. Sense
stayed unclear on all93 definitionless witnesses, while other axes rejected82;
aggregate uncertainty can disappear without new semantic support. Both otel/steel
witnesses passed all three axes against hotel evidence: correlated model agreement
is not independent validation. Next hypothesis: observe POS first, compare metadata
in code; preserve restrictions and test before introducing any automatic veto.

**[2026-11-08]** Allowed-category membership can mask a wrong contextual POS.
Observed D1POS matched57/129 selected clear audit categories (nounconstant81/129);
`other` absorbed104/321. In five mismatches another allowedPOS still matched;
`nordic`noun vs observedadjective and `idiot`adjective vs observednoun were accepted
by the combined candidate. Compatible context counts are not correct POS analysis
counts. Report direct POSagreement, subset selection and same-occurrence alignment
separately. Preserve morphology as notinferred; a category matcher cannot certify
number/gender or resolve source-bounded sense gaps. Dedicated POSbaseline is an
experiment to verify, not an assumed improvement.

**[2026-11-09]** Better POS can expose hidden semantic false accepts. Romanian
spaCy raised selected POS agreement57→112/129, but replacing only D1 POS increased
rejected-audit acceptances1→6. Previously other/unclear masked D1 sense/quality
errors (otel/oțel, foreign-language flanc, incoherent text). Keep direct POS and
hybrid acceptance metrics separate; correct syntax cannot certify language,
meaning or witness quality. Bind comparisons to context hashes, not only IDs.

**[2026-11-09]** Inspect characters before interpreting escaped tool output.
A rendered repr suggested literal backslash-n, but all181 affected contexts
contained real newlines. Preserve original bytes and count/codepoint-check the
suspected escape before planning normalization or explaining model behavior.

**[2026-11-09]** Local language ID and structural links are evidence, not semantic
certificates. langid on exact target segments removed the French flanc acceptance
but also removed eligible Romanian versant/cioareci/implementa; quality flags only
abstained on unresolved zirconiu. All21 explicit number checks matched, so better
restriction plumbing did not discriminate the mistakes. Preserve same-occurrence
candidate senses, language and surface-quality signals separately; report paired
useful acceptances lost, and never tune exception lists from audit reasons.

**[2026-11-09]** A native Choice sense ID is a proposal, not semantic validation.
The exact-occurrence pilot selected the sole hotel definition for both steel
contexts of otel, and selected adjective senses for proper names Dorian/Roman.
Conversely, tanc/semn/la received none_supported despite relevant supplied senses.
Preserve parent definitions, all source candidates and an abstention option;
report selected-sense POS versus observed POS separately from global permitted
POS membership. Twenty-four of25 rejected eligible contexts had >5 candidates,
but that stratum also gained useful acceptances: candidate-count effects are
hypotheses, not grounds for post-hoc vetoes. Audit eligibility is not sense-ID gold.

**[2026-11-09]** A confidence cutoff can retain semantic mistakes while discarding
valid multi-sense contexts. On saved sense Choice results, p<.5 removed4 rejected
acceptances but lost48 eligible contexts on150; on50 it removed1/lost2. Both
otel/steel→hotel mistakes survived p and margin probes. Candidate count correlates
with lower maxima/margins; different option sets are not directly calibrated
confidence. Selected-POS mismatch also removed1/lost6, so inspect it without
assuming a production veto. For exact serialized threshold boundaries, subtract
Decimal(str(p)) values: binary .5-.4 can fall below .1 accidentally.

**[2026-11-09]** Criterion order needs explicit identity and verification.
Python dict equality and canonical sorted-key hashes ignore order; distinguish
normal/reverse request IDs and check ordered keys in frozen payloads/receipts.
In the209-pair D1 pilot,21 labels differed between orders (unclear20→1), despite
adjacent counterbalanced AB/BA requests. Only3 hybrid contexts changed, so report
pair and context levels separately. Without identical-order repetitions, do not
attribute every difference solely to order. Pairwise definitions lost9–10 eligible
acceptances on150 to remove1 rejected acceptance; finer prompts did not establish
a reliable semantic gate, and one otel/steel→hotel mistake persisted.

**[2026-11-10]** Cross-model semantic gains can be hidden by existing pipeline vetoes.
Luna supported19/23 and10/12 eligible contexts, but unchanged D1 spelling/spaCy POS
reduced acceptance to14/4. Report the sense axis and final hybrid separately;
zero rejected hybrid accepts does not imply zero semantic false accepts. Global
witness-quality rejection (sexual) is not sense-ID gold. Correct context acceptance
can also hide child-supported/parent-contradicted predictions (țărancă); inspect
candidate consistency before treating alternative-model outputs as training labels.

**[2026-11-10]** Replay should validate originals, not silently repair them: rebuild
CSV projections in a temporary copy and compare before publication. Archive
transport timeouts before explicit identical retries; thread/turn-start without a
final answer proves only no answer observed, not absence of provider inference.
Count all client attempts and verify their nonoverlap, including failed attempts.

**[2026-11-14]** Exact-span selection conditions the spelling experiment. Every
one of the 153 selected spans already contains the target spelling. Replacing the
D1 spelling judgment measures the effect of removing its veto on these witnesses.
On 50 it recovered four eligible contexts with Luna but admitted a rejected medical
list and an unresolved product title. Report witness quality and lookup coverage
before extrapolating spelling results to the inventory.

**[2026-11-14]** Corroboration costs depend on the selected document pool. For five
of nine eligible Luna losses on 150, the frozen pool had one document while the
source held two. Count both pools. The ambiguous *ceruit* title shared supported
definitions with a good document and survived, so cross-document agreement alone
cannot establish the quality of the target passage.

**[2026-12-13]** A set-based L1 audit and last-row-wins upload can disagree
even with perfect Jaccard, precision and recall. Reject ambiguous identities
before aggregation and plan writes from the exact rows that passed. Keep the
row snapshot out of serialized audit summaries used by other workflows.

**[2026-12-13]** A missing receipt inside a sequential history is different
from an unfinished suffix. Validate the full filename sequence and published
CSV presence before resuming. Verify archived predictions without writing
into the campaign. Report historical runtime verification separately when the
pinned executable has disappeared.

**[2026-12-13]** Mapping equality ignores key order. In a Choice experiment,
compare the ordered criterion keys as well as their definitions. The same
permutation passed two former validators and failed the paired-sense validator.

**[2026-12-14]** A severe-case CSV is a union over the methods in that
experiment. Including constant3 selects every true 1 and 5 even if D1 is
correct. Compare per-method cohort counts, never CSV sizes across experiments.

**[2026-12-14]** A POSIX directory rename can replace a concurrently created
empty destination despite an earlier existence check. Use atomic no-replace
semantics. Before sealing nested predictions, compare their current digests
to the inner manifest or the parent can certify a changed comparator.

**[2026-12-14]** Verify nested manifests independently. A regenerated outer
digest can cover an altered child result that still contradicts its own
manifest. Historical D1 directories also contain unsealed audit files.
Report these separately and never execute them during integrity checks.

**[2026-12-14]** Digest agreement alone admitted modified human levels and
predictions. Replay each fold with frozen inputs and saved parameters.
Check probability bounds before floating-point tolerance and verify the
header even if a severe-case CSV contains no observations.

**[2026-12-14]** Python equality accepts False as 0 even inside nested
lists. Compare JSON types recursively when validating decisions, counts
and confusion matrices. Rebuild inherited metrics from validated rows.

**[2026-12-14]** Replay can match predictions even after training IDs are
replaced in a resealed fit ledger. Derive expected IDs and groups from
frozen partitions, check multiplicity and cover every inner candidate.
Validation IDs belong exclusively to the reserved inner fold.

**[2026-12-14]** Fixed model hash, request objects and load configuration
did not guarantee identical D1 distributions across runs. For păpușire,
P(4 or 5) crossed 0.5 by a small margin. Preserve distributions and
distinguish exact offline replay from live stability.

**[2026-12-14]** Two literal dictionary definitions can paraphrase one
technical meaning. The usage_labels field also contains grammatical
annotations. An empty-label count excluded urni and promoted boraci.
Compare lexical coverage across cohorts before interpreting the filter.

2026-12-14 — FineWeb retained contexts are capped at two here. Count distinct
normalized document hashes per exact form and compatible POS. Zero retained
witnesses cannot establish rarity. Compare a documents-only control to see
both the protection and the useful corrections lost by requiring D1.

2026-12-14 — Distinct normalized document hashes can still repeat the exact
same retained snippet (vaginism in the 1,000). Check passage duplication
separately before treating a second witness as independent support.

2026-12-14 — Match usage restrictions to the observed POS before reporting
document support. The rare verb sense of plici does not mark its two noun
occurrences. Missing senses remain unknown even with a compatible category.

2026-12-15 — Before tuning a directional override, split residual errors by
eligible starting level. All four remaining severe true-5 errors start below
4 and cannot be fixed by tuning the 4→3 filter.

2026-12-15 — On the saved FineWeb vocabulary the IN key contains only
„in”, although both reviewed passages use the preposition „în” without
diacritics. Scrabble membership can miss competing running-text spellings.

2026-12-15 — Separate detection from correction. A +1 move rescues only
baseline minus reference = −2 and introduces severe errors at +1. Detecting
a three-level underestimate cannot by itself justify a one-level correction.

2026-12-15 — A Romanian spelling with final a can be a correctly written
definite noun even when the target is a verb and an alternative ends in ă.
Check morphology and lemma support before attributing the POS mismatch
to diacritic loss. spaCy lemmas can disagree across passages.

2026-12-16 — Require agreement within each context as well as across documents.
For pensula the same passage contains both pensula and pensulă as spaCy lemmas.
Selecting just the first matching lemma can conceal the disagreement.

2026-12-16 — FineWeb snippets lose case before storage. The existing CoRoLa
ZIP retains a separate case-sensitive word list. Count capitalized tokens
before normalization and keep this research-only signal out of production.

2026-12-17 — Size the evidence backlog by exact form after validating
agreement across POS rows. The frozen inventory has 77,698 records but
75,147 forms. Two raw documents only qualify a form for POS screening.

2026-12-17 — A DEX cache path keyed by stripped spelling matched a different
original on 1,309 of 28,145 forms. Verify exact original and parent chain
before extending LOC categories. The extension adds 43 eligible forms.
Check stacked PR ancestry even after GitHub reports merged. #113 reached
the old parent branch after #112 had already landed in #102.

2026-12-18 — Nemotron Decision Score requires the entire request to fit the
physical batch. An 8192 context with batch 512 failed on 3636 tokens.
Context, evaluation and physical batch 4096 with parallel 1 passed all 200.

2026-12-18 — For paired prompt experiments, cache by the entire rendered
request. The 61 originally empty sense lists make both POS-only comparisons
duplicates on those forms. Count coverage separately from actual requests.

2026-12-18 — Exact query validation and cross-page discovery are different
operations. A page may include a separately attributed headword with a
different Scrabble key. Search by heading, validate each entry and LOC POS,
and never inherit a definition from the query. In the 8,132 audit, 213 of
552 supported forms appeared only under other Scrabble keys.

### 2026-12-18 — Check noun gender before consuming lexical evidence

LOC family N collapses distinct original codes. Retain the raw codes and
check each sense separately. A matching noun sense can coexist with a
conflicting one. Two compatible spaCy observations also do not guarantee
membership in the exact LOC set (43/1,287 previous entries).

### 2026-12-18 — LM Studio Decision input size

Check physical batch size as well as context length. LM Studio rejected
4,566 tokens with context 8,192 and physical batch 512. Setting context,
evaluation and physical batches to 8,192 preserved all 39 senses of masă.

### 2026-12-18 — Prediction shift and human error are different measures

Count crossings of the absolute-error threshold separately from the size
of the prediction shift. Four 4 → 3 shifts on true L5 introduced severe
errors, while 16 drops of at least two levels fixed severe errors on L1–2.

### 2026-12-18 — Check the support of frequency cutoffs

The local Romanian wordfreq best list starts above one per million.
No positive observation can test a threshold below that floor. Keep
missing entries separate and check error magnitude within the severe
bucket too (as worsens from 2 to 3 while remaining severe).

### 2026-12-18 — Stacked merges and inventory demand

Check actual trees after stacked merges. #115–117 were merged into
already-merged parents. Main lacked all three. For a directional rule,
compare conditional second-call rates separately from full-pair costs.

### 2026-12-18 — Number restrictions in nested senses

graminee has a plural parent and a singular child. Project the nearest
explicit restriction consistently into grammar and usage labels. Retain
the parent definition as context and preserve the original source tags.

### 2026-12-18 — Conditional controls

After a defined-first campaign, a blank control for a defined score other
than 3 is intentional. Verify completeness against the conditional rule
and request hashes. The 509 controls cannot estimate the unconditional
POS-only distribution for 1,768 forms.

### 2026-12-18 — Exact POS pairs can still be semantically weak

Both contor snippets pass spelling, POS, lemma and basic quality checks,
yet both concern weight-loss products. Keep semantic support separate
from automated context diagnostics and baseline distance.

### 2026-12-18 — Distinguish spelling conflicts from sense gaps

Both sarma snippets point to sârmă, while taler has two coherent uses for
a scale pan missing from the supplied kitchen-vessel sense. Separate
orthographic repair from dictionary coverage and noisy text.

### 2026-12-18 — Measure semantic decisions at both levels

A repeated candidate across two documents does not prove a sense match.
Nemotron repeated a candidate for both noisy flirta snippets. Separate
binary support, exact candidate agreement and shared sense detection.

### 2026-12-18 — High Choice confidence can survive noisy text

The incoherent colora snippet scored 0.9664. Moving the pair minimum
from .90 to .95 lost two supported pairs without removing this error.
Track text quality separately from confidence and report recall against
all audit positives, including pairs missed before filtering.

### 2026-12-18 — Measure incremental filtering on the same pairs

Strict window length caught one false confirmation and lost one correct
one, both already below .90. Compare retained identities against the
confidence-only control to avoid double counting upstream abstentions.

### 2026-12-18 — FineWeb counts beyond the concordance cap

The two-snippet cap does not cap document counts. Subtract saved hashes
from primary document counts and distinct saved hosts from host counts.
Extra form-document pairs can overlap across words. Do not infer semantic
support or local availability of the missing text.

### 2026-12-18 — Check diversity after matching POS

Extra host counts and matching POS counts cannot be combined independently.
For gheată both fresh hosts yielded adjective predictions while the sole
additional noun came from an original host. Intersect the filters per snippet.

### 2026-12-18 — Distinguish original pair agreement from new evidence

A vote from a new document can change the support for a form without
resolving either original snippet. Count disagreement with the original
pair separately from verified new-snippet errors. Six of eight added
disagreements had a single candidate, limiting any inference about order.
LM Studio CLI defaults used 2048/512 batches. Verify both batch sizes
before inference when reproducing the 4096/4096 native configuration.

### 2026-12-19 — Separate abstention frequency from ranking ability

Unclear won only once in 100 contexts. Its probability ranked false
acceptances better than none_supported in the single-candidate subset,
but the ordering reversed with multiple candidates. Report both slices
and keep the audit's inconclusive label separate from model abstention.

### 2026-12-19 — Validate the actual review budget

The within-stratum AUC winners repeated in all folds yet their pooled
raw scores found six errors at ten slots versus eight for unclear alone.
Check the fixed-budget ranking and the population surviving other gates.

### 2026-12-19 — Fit the percentile reference inside each training fold

Apply the current fold's chosen signal to both training and held-out
observations. Other folds' held-out scores can depend on the target
labels. Preserve exact ranks and check ties at the budget boundary.

### 2026-12-19 — Separate split stability from generalization

Repeated grouped fits reuse the same pooled votes. Raw unfitted rankings
are constant by construction. Report paired comparisons and mixed ties
at the cutoff separately from the number of repeated rounds.

### 2026-12-19 — Disjoint words can share FineWeb documents

The November and December cohorts have no spellings or exact snippets
in common, yet 22 November contexts share 14 document hashes with the
December pool. Check document identity before claiming independence.
Binary eligibility cannot establish shared sense identity across documents.

### 2026-12-19 — Transferred percentile ties can dominate short queues

The Nemotron conditional percentile maps 49 of 101 positive D1 votes
to 38/43. At ten slots, ordering tied scores can move the result from
zero to four errors. Report bounds and distinct forms alongside hits.

### 2026-12-19 — Preserve long candidate lists in native Choice

The archived 40-sense request failed at 4096 and succeeded unchanged
with 6384 input tokens at 8192. The 156-grid peak was 6880. Retain
candidate order and check context and both batch sizes before replay.

### 2026-12-19 — Separate snippet eligibility from local sense choice

Both rejected rănire snippets on distinct hosts selected the same sole sense
above 97%. Check candidate count and original rejection reason before treating
cross-document agreement as evidence of coherent usage.

### 2026-12-20 — Compare complete POS requests before cache reuse

Only 430 of 509 archived controls match LOC-only inputs. Removing senses
from a definition-enriched payload can retain additional POS labels.
Compare request hashes and the actual archived payload before reuse.

### 2026-12-20 — LOC stress removal can merge heterogeneous rows

For mânca, T 1 coexists with VT 11 after removing the stress mark.
Use the corroborated transitive paradigm for ID 118802 only. Avoid
inferring a global POS mapping from this collision.

### 2026-12-22 — Check project status before diagnosing executor login

The dedicated pooler returned tenant/user not found while the provider
reported the project inactive. This failure alone does not establish
credential drift. Verify project availability before changing credentials.

### 2026-12-22 — Validate each input before combining path-keyed digests

A snapshot argument equal to inventory.csv let the later output digest
overwrite its expected digest in the preview map. Verify the snapshot
independently before constructing the map. Covered by the private replay.

### 2026-12-22 — Table privileges alone miss column grants

A restricted OrioleDB executor with SELECT(singleton) on the private
installation receipt still passed the table-level privilege checks.
Inspect column ACLs and grant options as well. The production-adapter
rehearsal exercises both cases.

## 2026-12-22 · Repeated participle tags can share the same error

Both FineWeb excerpts for clorhidrat yielded clorhidra without a LOC
verb. Check the observed lemma against LOC and retain occurrence-level
ambiguity even when two hosts agree. A shared candidate ID alone cannot
establish which sense was used.

## 2026-12-23 · A dictionary phrase can survive an empty standalone sense

Acetic has no standalone definition in the selected tree. Both archived
documents attest acid acetic after allowing acidul as the inflected head.
Keep phrase evidence separate and anchor it to the target offset.

## 2026-12-23 · A single common candidate can mask a verbal use

Descojit matched one adjective on both hosts despite a previously
rejected verbal occurrence. Report prior contextual rejections separately
from unresolved cases and count severe regressions alongside fixes.

## 2026-12-23 · Unicode clitic hyphens matter for participle checks

The archived le‑a descojit uses U+2011 and spaCy reports ADJ. Test the
auxiliary at the occurrence offset including Unicode hyphens. Excluding
every possible participle also discards ghemuit and muls on the corpus route.

## 2026-12-23 · Search retained windows beyond the anchor word

Five additional FineWeb documents survived only under other anchors.
Two extra descojit windows were duplicates by document. Count distinct
document hashes and hosts before interpreting lexical replication.

## 2026-12-23 · Disjoint row groups can share hosts

For muls the second FineWeb sample had ten compatible hosts after
participle and supine filtering. Removing hosts from the original sample
left eight. Track document, host and row-group overlap separately.

## 2026-12-23 · Separate coordination from list risk

Both new învinețire contexts involve coordination with sau or ori.
A blanket coordination exclusion removes both. Measure it separately
from comma lists. Two hosts for ghemuit can also support different POS.

## 2026-12-23 · Check redundant syntax gates per fragment

Removing the coordination ban from strict syntax changed zero of 321
decisions. Explicit adjective agreement or nominal role already excluded
those cases. Compare each gate both before and after positive evidence.

## 2026-12-23 · Report the participle denominator before exclusions

123 forms overlap between 151 dictionary participles and 168 observed
participles. Ten dictionary forms have paired lexical evidence and zero
observed forms do. Zero losses in the latter group cannot establish safety.

## 2026-12-23 · Dependency labels alone do not license agreement

In a căror satisfacere the relative tracks its antecedent. In cea a cărui
întemeietor a pronoun was linked as det. Check the actual relation
before comparing features. Exact inflections also refuted both spaCy
plural readings of pecete and the feminine plural reading of vierme.

## 2026-12-23 · Check applied scores against held forms

The proposed export differs from the verified snapshot for 55 held
forms (58 IDs). Reconcile holds by production ID before collapsing to
exact spelling. Keep protected scores out of accuracy estimates.

## 2026-12-23 · Check whether a regression was observable

Only a true 5 can become a new severe error under 4→3. None of the
15 distinct controls selected across nine frequency variants was a
true 5. Report this blind spot alongside zero observed regressions.

## 2026-12-23 · Count families and missing scores separately

Dictionary was routed after minimal=4. Of 39 Nemotron alerts on the
FineWeb subset, 35 appear only there. Prompt variants are correlated.
Three true fives on separate controls had minimal=3 and bypassed that gate.

## 2026-12-23 · Check holdout support after family exclusions

Legacy campaigns cover every spelling. Excluding all recent screens
and predictions left only 24,967 current level-4 forms. Separate the
screen-only stratum and disclose absent classes before interpreting
a holdout. New blinded votes cannot undo historical selection bias.

## 2026-12-23 · Reopen completed campaigns after publishing review cards

A synthetic 3,000-vote run exposed cards.json being read as a vote.
Check restart after the downstream projection exists as well as mid-run.
Keep review answers outside the vote receipt set.

### 2026-12-23 · Panel independence
When a judge contributed to the current scores, preserve agreement and
coverage for the remaining judges separately. Blind prompts alone cannot
remove shared-model dependence.

## 2026-12-26 · LOC6 insertion provenance

Cohort membership survives scoring. An UPDATE then cohort registration in
one transaction fooled a transaction-ID check. Capture actual inserted words
via the V7 statement transition table and bind epoch plus revision. Verified
on PostgreSQL 16. Rehearse on target storage before deployment. An unchanged
4 still needs an application event to prevent repeated classification.

## 2026-12-26 · LOC6 receipt identity

A checksum over the response alone survives copying to a different ID with
the same native payload. Include the queue fingerprint and ID in the receipt
key and checksum. Keep diacritic folding restricted to leakage screening.
