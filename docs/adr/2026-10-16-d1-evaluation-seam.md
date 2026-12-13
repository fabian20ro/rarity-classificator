# Sequential scoring and offline evaluation

Date: 2026-10-16. Status: implemented experimental path.

The current classifier combines chat generation, repair, CSV orchestration and selection. D1 returns typed distributions; reusing chat repair would create misleading abstractions. Evaluation also needs failures and abstentions that the existing production CSV cannot represent.

Decision: one small `BatchScorer.score_batch(items)` Interface returning an explicit `Outcome` per ID. D1, existing chat, and frequency thresholds are Adapters. The campaign module owns checkpointing, CSV projections and manifests. Dataset preparation and statistical reports are pure offline workflows. D1 is opt-in through `evaluation-run` or `step2-score --backend d1`; the existing chat Step2 remains the default and retains its established orchestration. `ChatScorer` allows programmatic experiments through the new Interface without changing legacy repair behavior.

One word per D1 request, one blocking request at a time. No worker pool, async scheduler, model loader, downloader or automatic fallback. Read-only preflight requires one already-loaded decision instance, uses that instance ID for inference and rejects identity/configuration changes. The caller must keep the server's model configuration stable during a campaign; the adapter cannot atomically lock LM Studio's UI against external changes.

Durable per-ID JSON contains raw requests/responses and outcomes. CSV projections refresh every 100 committed records and on clean completion/interruption; restart rebuilds them from validated records. No response payload accumulation in RAM, no full CSV rewrite per word. Manifest pins vocabulary, evidence, rubric, thresholds, implementation digest, user-declared runtime version and supplied model-file digest. The supplied model file is hashed, but the server does not prove that its loaded weights match that local file; operators must select the matching artifact. Raw class probabilities are not calibrated correctness estimates.

Architecture principles applied:

- KISS: synchronous requests, plain functions, one dataclass and Protocol; no framework.
- YAGNI: no fine-tuning, trainable hybrid or calibration infrastructure before gold labels justify them.
- DRY and Rule of Three: reuse existing CSV codec, repository and locking; abstract shared scoring only where actual adapters vary. Small source-specific parsing remains local.
- SoC: transport, lexical evidence, persistence and metrics evolve independently.
- POLA: chat stays default; no implicit model loading; unsupported D1 Step2 flags fail visibly.
- Fail Fast: invalid identities, probability vectors, source schemas and changed manifests stop unsafe resumption. Item-level HTTP failures remain visible outcomes.
- Gall's Law: offline, testable vertical slices precede live pilot and replacement.
- High cohesion / low coupling: each module owns one behavior; campaign knows no HTTP details.
- Explicit dependencies and composition: injected scorers/HTTP session; no inheritance hierarchy or service locator.
- Reproducibility: immutable inputs, versioned policy, retained probabilities and explicit missingness.

Step5's exact-count local-ID selection and Step4's semantic gates remain separate. D1 scores do not automatically implement exact-K selection. No upload or production default change in this feature.


## 2026-10-21: exact surface across valid POS

Keep the existing BatchScorer and CSV boundaries. Add a separate versioned
`forms.csv` lexical contract rather than extending production BaseWordRow or
reinterpreting its `type` column. The request exposes `inventory_type` as historical
metadata plus optional all-POS evidence. The rubric uses the most familiar valid
sense of the literal surface; normalization never lemmatizes or strips diacritics.

Source-bounded LOC/curated evidence is separate from human labels and assistant
estimates. Exact-form reference kinds gate metrics, preventing the113 opaque
initial pilot labels from entering the clarified-target comparison. Raw frequency
and ranking comparisons precede any threshold fitting. Rebus uses sequential local
cache extraction with target-page exclusion and exact-definition deduplication.
No new scoring framework, parallel inference, automatic model load or upload path.

## 2026-10-24: frozen complete wordfreq scorer

Use two plain CSV functions in `evaluation.wordfreq_baseline`: freeze a model from
an explicit pilot/reference/frequency snapshot, then score an explicit inventory
from that model and compatible exported frequencies. Calibration imports the fitter
lazily; scoring never refits or imports wordfreq, sklearn, DB clients or model
transport. CLI handlers dispatch before database configuration. Keep the existing
abstaining FrequencyScorer unchanged; the offline workflow applies an explicit
recorded fallback to its unresolved outcomes. No integration with production Step2.

Frequency exports now pin exact lookup policy and normalized full-corpus digest,
in addition to package/version/language and inventory/export hashes. Each scoring
input must be an export for that exact inventory; a subset cannot masquerade as
missing evidence. Configuration identity is a canonical-content SHA256. Every CSV
row carries the model identity, frequency and direct/fallback route. Preserve all
inventory IDs/POS, including repeated forms; no lemmatization or diacritic stripping.
Publish staged output directories atomically and refuse existing output paths.
A shadow export is an operational artifact, not authorization to upload or evidence
of accuracy on unlabelled inventory. Step5 and upload gates remain independent.

## 2026-10-25: local lexical evidence and fallback experiment

Two plain offline CSV functions: local_evidence exports source-bound senses and
features; local_fallback validates artifacts and runs grouped comparisons. Reuse
exact normalization, threshold fitter and metrics. Keep extraction label-free and
retain unresolved identities/POS instead of transferring lemma evidence. A small
fixed tree is evaluation-only; shared direct thresholds fit inside training folds.
No production scorer integration or alteration of the frozen wordfreq configuration.
Local sources stream sequentially by file; outputs publish atomically with hashes.

Mention counts carry a mandatory sidecar tying the exact inventory to a versioned
corpus, source ledger, extractor and checked derivation; hashing a bare counts CSV
is insufficient provenance. Explicit singular/plural restrictions participate in
sense alignment. A child's explicit number scope overrides its parent's; usage
preferences such as “mai ales la plural” are not exclusive restrictions.


## 2026-10-27: bounded FineWeb2 evidence and comparison

Keep source extraction and fold-local evaluation as independent CSV functions.
FineWeb2 is optional offline research, never a production scorer/DB integration.
PyArrow21 reads only required column chunks through an explicit seek/read adapter;
pre_buffer=False/use_threads=False. HTTPAdapter.send returns headers without the
Requests Session redirect-body drain; all body reads and redirects are controlled.

One locked campaign binds inventory, pinned shard metadata, policy and implementation
hashes. Reserve payload+8192bytes/request before transport, and document attempts
before decoding; uncertain reservations survive interruption. Default transfer cap
1GiB includes40MiB dependency allowance. No corpus cache or full shard file; range
cap64MiB, selected-group uncompressed cap128MiB, free-disk floor5GiB. HTTP accounting
is conservative application payload/reservations, not a TCP/TLS wire-byte meter.

Checkpoint schema, campaign binding, state digest and progress validated on resume.
CSV generation becomes readable only when its manifest is published; a low-space
provisional manifest is invalidated before rebuilding resumed projections. Complete
runs replay locally without network; exhausted hard budgets cannot be reset in place.

Freeze seeded rowgroup order across all shards and per-shard document quotas before
labels. Partial groups use leading rows; frequencies describe this bounded sample,
not a uniform document sample or unbiased whole-corpus estimate. Count attempted
documents before filtering. Exact Unicode token policy retained; temporal-slice-local
text deduplication, explicit source/language exclusions and bounded concordances.
Primary2020–2024 and older2013–2019 counts remain separate.

Evaluator validates complete-inventory source CSV/hash binding and keeps the shared
wordfreq path fold-local. Only balanced sample plus5tokens/3docs/2hosts can enter
the fallback; minimum10 eligible training forms/two levels. Unsupported inputs
remain4. Three existing label views/4vs5 diagnostics, no new annotation or tuning.


## 2026-10-28: CoRoLa research evidence and shared grouped comparison

Keep public CSV seams: `export_corola_frequencies` consumes a local published TSV,
release receipt and full inventory; `evaluate_corola_fallback` consumes validated
CSV artifacts plus existing labels/groups. No new production scorer or DB/LM path.
CoRoLa source identity, complete counts/denominator and exact-form consistency are
validated independently; no invented document/host fields. Published source and
modified lookup artifacts stay local to the authorized noncommercial experiment.

FineWeb and CoRoLa now use one private grouped-frequency engine with a small
validated evidence record. Source validators and support rules remain in adapters.
This consolidates repeated grouped orchestration while preserving FineWeb's public
CSV/result behavior and source-specific policy. Local lexical-tree evaluation keeps
its distinct model. Test public CSV functions, not helper internals.

CoRoLa denominator is the complete published filtered word list, not a guessed full
corpus token count. Normalize only NFC/cedilla/casefold, preserve all IDs/POS, sum
source spelling aliases. Missing source counts remain4. The source improves coverage
but fails the severe-error gate; neither frozen scorer configuration nor upload
workflow changes.


## 2026-10-28: Source-scoped lexical variant witnesses

Keep `export_local_evidence` as the public CSV seam and `evidence.csv` compatible.
Add `variants.csv` plus additive sense fields for target POS detail, source entry,
dictionary, declaration and variant number restriction. Manifest extraction revision
`explicit-variants-v1` distinguishes the repaired algorithm; all outputs remain hashed.

A relation needs an explicit semantic variant declaration and identifiable target POS.
Bind structured meanings to the same dictionary/headword/POS; reject ambiguous
homographs. Raw MDA2 extraction supports only bracket headers and consecutive numbered
meanings. Preserve variant gender/usage and meaning restrictions; contradictory own
POS or number scope remains unresolved with a reason. Relation support does not imply
all meanings recovered. No inference from redirects, spelling similarity or examples.

Keep format-specific parsing local; no new framework, scorer coupling, frequency
transfer or database/model path. Coverage is source-bounded, never a completeness or
familiarity claim. Test CSV behavior, negative cases and provenance through the public
function. Frozen scoring configuration and human labels remain outside this repair.


## 2026-10-30: exact-form evidence audit before independent judges

Keep the approved sources-to-CSV boundary. `audit_form_evidence` consumes the frozen
form sample, full inventory, and existing lexical/exact-form exports; outputs one
coverage row per form, all original memberships and source-scoped contexts. Reuse
existing parsers; do not add scoring, model or DB dependencies. A thin CLI delegates
to the same public function.

Validate complete membership/POS and mandatory hashed provenance/revision before
export. Parent joins include source, heading, POS detail, dictionary/entry/variant;
unresolved parents never become usable context. Missing evidence stays explicit.
LOC POS coverage is source bounded, never exhaustive semantic completeness or score
confidence. Empty example-based form contexts are valid: do not fabricate examples
just to adapt lexical definitions into that older schema. Atomic new directories,
no overwrites; tests at the CSV seam. Native scores and labels remain separate.

## 2026-10-30: provider-neutral sequential chat judges

Reuse `run_campaign` and `Outcome` for durable per-form receipts and predictions.csv.
The new CSV collector validates complete exact-form lexical evidence before HTTP;
its small Chat Completions adapter returns a strict integer judgment or explicit
failed outcome. Model loading, RAM/live-instance checks and credentials stay outside
in the runner/session. No Step2 default or upload integration.

No fabricated probabilities or confidence: use `probabilities=()`, `confidence=None`.
The legacy run.csv projection therefore stays empty; evaluate predictions.csv. This
prevents research-only judgments from masquerading as upload-ready scored runs.

Pin endpoint, requested model, provider options, lexical/prompt implementation
hashes and runtime metadata in the existing campaign manifest. Options are copied
before the manifest and scorer are created. Raw failed HTTP/JSON results are retained;
no repair, retry or implicit alternate-model route. One final assistant response,
matching identity, stop finish reason, exact schema, no duplicate keys/refusal/tools.

The same fixed evidence CSV and prompt can be reused with another compatible
Chat Completions endpoint. Provider-specific reasoning/token options remain explicit;
GPT availability, alias resolution and concrete parameter support require a later
separate probe/campaign. No GPT inference is implied by this interface reuse.

A separate offline CSV comparison joins human references only after inference.
It requires full identity coverage, reports native failures separately, uses the
frozen baseline explicitly for complete coverage, and reports severe>=2/excess loss,
4/5 diagnostics and deterministic review queues. Ranking has no human-label input;
selected cases are assessed afterward. No calibrated confidence or automatic promotion.

Curated contract contexts are a separate evidence source and must not disappear
when projecting parsed dictionary senses. Merge all contexts, preserving every POS
and existing restriction. Keep source metadata and illustrative examples out of
model state. If meaning prose contains reviewer instructions, use an explicitly
audited complete projection CSV; validate original identity/POS/meaning, hash it,
and retain original/projected text in provenance. No word-specific scoring rules or
automatic lexical blacklist. Curated, label-exposed evidence remains exploratory;
source fidelity is not the same as independence or exhaustive semantic coverage.

## 2026-10-31: native Codex judgments when no API credential is configured

Add a small `collect_codex_csv` adapter at the existing CSV/campaign boundary. Reuse
the frozen chat rubric/schema/evidence validator, `Outcome`, campaign checkpoints and
offline comparator. The executor owns a fresh sequential CLI process, environment,
raw receipt and configuration; collection validates native JSONL directly. Do not
fabricate an HTTP response or claim the requested model is a server-attested identity.

Codex contributes a generic managed wrapper and may expose tools despite local
feature toggles. Treat this as a separately disclosed GPT-through-Codex evaluator.
An empty non-repository cwd, ephemeral sessions, minimal inherited environment and
inspected context exclude project history/labels. Accepted runs require zero tool
events. Any tool/unknown event, malformed event stream/item, runtime warning or stderr
quarantines the campaign and stops; quarantine cannot be resumed. Native answer-schema
failures remain explicit failed outcomes. Model output is never silently repaired.

The runner saves stdout/stderr before validation. Only post-collection analysis reads
references or other predictions. Source, CLI binary/catalog, configuration and runner
hashes are pinned. Confidence remains unset and legacy run.csv stays empty. Existing
HTTP collection stays available for a later directly authenticated API experiment.


### 2026-10-31: research proposal, operational baseline and review remain separate

Retain the approved CSV boundaries. Verified source audits project lexical-only judge
inputs with separate provenance. Fixed label-free routing requires GPT–baseline gap≥2
and a usable context for Qwen; no numeric blend or agreement-based review veto.
`operational_level` remains baseline, `proposed_level` GPT or explicit technical
fallback. Risk is ordinal/unknown, not inherited scalar confidence. The immutable
review pack contains at most50 forms, real source senses or explicit missingness,
and no model estimates; a distinct storage namespace preserves previous rounds.
The1,000-run evidence supports orchestration/coverage, not population accuracy.

## 2026-11-08: context compatibility is a semantic result, not a rarity score

The semantic pilot uses a separate CSV boundary in `evaluation/d1_compatibility.py`.
Native Choice returns compatible/incompatible/unclear for one context and the
complete source-bounded lexical evidence. Do not coerce these outcomes into the
five-level `Outcome`/Step2 contract. No production scorer or upload semantics change.

Reuse D1's read-only instance preflight and the existing experiment runner's model,
RAM, generator and sequential HTTP lifecycle. A small semantic collector owns durable
per-context intent/response receipts, validated replay and CSV projection. Failed or
uncertain transports stop; they never become semantic abstentions. Recovery requires
explicit review of the checkpoint and frozen request budget; no automatic retry.

Audit decisions/reasons/observed POS are excluded from inference. Comparison joins
the existing assistant audit only after inference and validates source/model/request
provenance. This measures agreement with a source-bounded audit, not human accuracy
or corpus-wide semantic precision. Raw witnesses/requests remain in local build
artifacts; versioned reports contain predictions and aggregate diagnostics.

### 2026-11-08: sequential semantic axes

Reuse the semantic collector with a fixed variant (joint/spelling/pos/sense).
The original joint question and manifest default remain compatible. Each axis
uses the unchanged word/lexical/context state and one native Choice question;
three sequential passes avoid implicit multi-question parallel evaluation.
No question depends on a previous answer. Lifecycle remains in the existing runner.

A separate offline comparator validates all three campaigns and the historical
joint receipts before joining on context identity. Any incompatible axis rejects;
all compatible axes accept; otherwise unclear. Persist individual distributions,
never an invented joint probability. Per-axis verdicts are diagnostics without
axis-specific gold labels. Sense confirmation requires the POS of the same use.

Preparation binds the prior run and exact code revision, requires equal model
weights/runtime and identical context states. Historical verification reads Git
blobs at that explicit revision and checks every frozen implementation digest;
it never rewrites old protocol hashes to match new code. The verifier version is
recorded separately. No model/corpus score/database/upload policy changes.

### 2026-11-08: observed POS before deterministic category comparison

Add observed_pos as a fixed semantic campaign variant. Its state contains only
word/context; the permitted POS set and lexical senses are excluded. The same
collector validates the configured Choice keys (19 here, unchanged3 for prior
variants), persists native distributions and resumes without repeated inference.
Model/RAM/generator ownership remains in the existing sequential runner.

A separate CSV matcher normalizes known source POS prefixes, preserves mixed or
unknown alternatives and retains original labels plus per-sense grammar/number/
form-relation provenance. Its result is category_compatibility, explicitly scoped
to pos_category_only with morphology_status=not_inferred. It does not certify
number, gender, transitivity, spelling or sense. No per-word exception table.

The experimental comparator replaces only POS and reuses saved spelling/sense.
The prior sense question still includes same-use POS/restrictions, but neither
that answer nor category membership is independent validation. Audit POS labels
are read after inference; only their unambiguous selected subset is suitable for
a category-agreement diagnostic. No production veto, rarity or upload changes.

### 2026-11-09: local POS observer is independent of the D1 transport

`evaluation/spacy_pos.py` owns two CSV seams: contexts through an injected native
POS tagger to durable token observations; saved observations plus the frozen D1
comparison to paired reports. `SpacyTagger` is a small SDK adapter; spaCy imports
and pinned environment/model checks stay in the offline experiment script.
Production dependencies, scorer/upload interfaces and D1 transport are unchanged.

Preserve exact context text and native token offsets/UPOS/tag/morph/dep/lemma.
Multiple contradictory target observations or tokenization mismatch abstain;
technical failure is durable and blocks implicit retry. Model/source/artifact
hashes bind receipts. Comparison also requires the control report's source hashes:
matching IDs cannot certify identical context text. Saved native observations are
reprojected without inference for offline comparisons.

Reuse existing category membership and axis aggregation. The result explicitly
remains a hybrid with historical D1 spelling/sense, not spaCy semantic validation.
Dependency pins are isolated in requirements/spacy-pos.txt, model revision/hash
in the experiment protocol; no mandatory spaCy dependency in the application.

### 2026-11-09: occurrence evidence does not certify semantic identity

A separate CSV module owns exact-offset occurrence-to-sense links and independent
language/surface-quality observations. Reuse native spaCy receipts/projections;
no new tagger or LLM execution. Each sense retains its own POS, explicit number
restriction, source relation, grammar and hash. Never union restrictions across
senses or infer hard constraints from paradigm notes. Candidate status is solely
morphosyntactic; semantic_status and semantic_quality remain unverified.

A pinned local langid SDK adapter receives only raw text; full-fragment and target
segment classifications are distinct. Durable receipts, source/model/code hashes,
invalid-response failures and offline replay follow the existing CSV boundary.
No application dependency or scorer/upload changes. The comparator evaluates
fixed acceptance-to-unclear ablations separately, never promotes previous rejected
or unclear contexts, and joins audit labels only for metrics.

### 2026-11-09: occurrence-specific semantic Choice

`evaluation/d1_sense.py` consumes the hash-bound occurrence package and all local
source senses, projecting only exact context/offset/before/text/after, observed
POS/morphology and lexical candidate data. Parent definitions remain attached to
individual senses. Structural candidate/excluded diagnostics cannot veto senses:
the POS observer is imperfect. Audit/ratings/language/quality verdicts stay out.

Dynamic Choice IDs S1..SN map to source sense indices/hashes outside the prompt.
`none_supported` is a clear contextual meaning outside the supplied candidates;
it is not proof of nonexistence in Romanian. `unclear` includes insufficient or
ambiguous evidence and exact probability ties. No local senses means automatic
unclear, with no model access. Durable native receipts retain probabilities;
failed/started receipts block implicit retries, and successful replay is offline.

The existing resource-guarded runner owns model lifecycle and sequential HTTP;
preparation freezes dynamic requests and conservative context budgets. A separate
verifier checks model/runtime/input/code hashes, usage budgets, nonoverlapping
transfers, RAM gates and unload before publishing the offline report. Compare
sense-only and fixed spelling/POS + new-sense hybrid on all existing contexts,
plus called/uncalled strata. Context aggregation is ANY none_supported, otherwise
ALL selected, otherwise unclear; this is a policy, not a reference annotation.
No gold sense IDs exist; no sense-ID accuracy or semantic-quality certification.
No rarity/scorer/upload interface or dependency changes; no DB operations.

### 2026-11-09: saved-distribution diagnostics are not scorer policies

`evaluation/d1_sense_diagnostic.py` replays the strict native sense comparison,
then owns CSV diagnostics of per-occurrence probabilities and source-bound
selected POS/number links. Reuse saved links by occurrence/index/hash; no new
normalizer, inference or POS veto. Missing probabilities remain missing; native
ties retain top-option probability separately from decoded unclear probability.
Decimal subtraction preserves exact serialized margin boundaries.

Context outcomes count a multi-occurrence witness once. Fixed acceptance-to-
unclear probes evaluate retained eligible/rejected/unresolved references separately;
none modify rarity or upload contracts. Minimum top probability is a descriptive
aggregate, not a joint posterior or calibrated correctness score. The CLI first
revalidates historical runtime receipts offline and publishes all results atomically.

### 2026-11-09: bounded pair verification shares the guarded runtime

`evaluation/d1_sense_pairs.py` owns deterministic whole-context selection, native
single-definition requests and paired CSV comparison. Reuse exact occurrences and
all local sense projections; no POS filtering. The seed, per-cell cost cap and
request ceiling are versioned policy, independent of audit/predictions. Every
selected context retains all occurrences/senses; definitionless contexts abstain.

Explicit normal/reverse variants are distinct request identities. Dictionary
membership equality does not establish criterion order; validate ordered keys in
frozen input and native receipts. Counterbalanced adjacent AB/BA requests reduce
run-order confounding. Pair agreement is not semantic correctness or independent
model corroboration. Per-occurrence any-supported aggregation precedes the existing
conservative context aggregation; alternatives may contradict without vetoing a
supported sense. Pair disagreement abstains in the separate consensus diagnostic.

The existing runner retains exclusive lifecycle/RAM/transport ownership. Extend
the existing verifier to both sense protocol kinds, with optional explicit Git
revision validation for archived code and runner hashes. Never rewrite historical
manifests to fit current code. Baseline receipts are revalidated before preparation
and reporting. No application dependency, rarity, upload or DB interface changes.
