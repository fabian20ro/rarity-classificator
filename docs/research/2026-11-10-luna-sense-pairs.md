# GPT Luna low versus D1: frozen occurrence–sense pairs

2026-11-10. Same209 pairs selected before the D1 experiment; no new human ratings,
rarity-score changes, database operations or local-model loading. This measures
semantic compatibility of existing contextual witnesses, not rarity prediction.

## Fixed design and model access

Configured `gpt-6-luna`, reasoning `low`, Codex CLI0.167.0. The
[official model page](https://developers.openai.com/api/docs/models/gpt-6-luna)
lists low reasoning support. The existing authenticated
[non-interactive Codex transport](https://learn.chatgpt.com/docs/non-interactive-mode)
provides JSONL receipts and schema-constrained answers. No credentials were copied
or published. Native CLI events do not attest the provider-served model ID.

Each pair uses exactly the frozen D1 **normal-order** state and question, including
criterion order, exact occurrence offsets, original spelling, observed POS/morphology,
definition, parent definitions and restrictions. No candidate removal, prompt tuning,
new examples, scores, audit annotations, cohort identifiers or predictions enter
model input. GPT returns only `label`: supported, contradicted or unclear. There
are no invented probabilities, confidence values or sense-level gold labels.

One ephemeral session per pair, synchronous subprocesses, empty working directories
outside the project, allowlisted OS environment, user configuration ignored, project
docs/memories/plugins disabled where supported. Synthetic assembled-context inspection
found generic managed tools/skills/style, but no project conversation or evaluation
answers. Generic Codex instructions persist: this is GPT through Codex, not a pure
API envelope matched to D1. Accepted receipts require no observed tool use, runtime
warnings or stderr. The inspection is not a raw provider-request capture.

The collector checkpoints intent before execution and raw results before validation.
Invalid sessions stop the campaign; no automatic repair or retry. One180s timeout
had only thread.started/turn.started, empty stderr and no observed final answer/tool.
Its native receipts were archived unchanged; the same request was explicitly retried.
That does not prove the provider never began inference or cancelled work immediately.
Sequential execution proof covers client processes.

## Denominators and interpretation

- 209 native pairs:133 on150,76 on50;58 occurrences,53 contexts,34 forms.
- Native150:32 contexts/23 forms;23 eligible,6 rejected,3 unresolved audit references.
- Native50:21 contexts/11 forms;12 eligible,6 rejected,3 unresolved references.
- Including definitionless witnesses:153 occurrences,146 contexts,82 forms;67/79
  contexts on150/50. All95 definitionless occurrences remain automatically unclear;
  they do not count as additional GPT judgments.

Occurrence aggregation: any supported→compatible; otherwise all contradicted→
incompatible relative to supplied senses; otherwise unclear. Context aggregation:
any incompatible occurrence→incompatible; all compatible→compatible; else unclear.
The hybrid keeps the same D1 spelling and spaCy permitted-POS checks. Missing senses,
source incompleteness, language and witness quality are not certified by this gate.

Comparators: historical spaCy hybrid, D1 Choice-list, D1 single-pair normal/reverse,
and pair-order consensus. The same selected contexts are used throughout. Reference
labels come from the existing assistant contextual audit, not independent human
sense judgments.150 is development data;50 has been inspected repeatedly. Pair
agreement is not accuracy, and normal/reverse are not independent voters.

## Reproduction and integrity

Local artifacts: `build/d1/luna-sense-pairs-2026-11-10/`. Prepared configuration,
model catalog, prompt/schema, frozen requests, protocol, assembled-context diagnostic,
raw native process/campaign receipts and explicit recovery journal are retained.
Dictionary prose and raw judgments stay local. Published CSVs contain identifiers,
labels and comparison metadata only.

From the implementation checkout, using the project's existing virtual environment:

```sh
PYTHONPATH=src python scripts/compare_codex_sense_pairs.py ../luna-sense-pairs-2026-11-10 ../luna-sense-pairs-2026-11-10/replay-new
```

A missing receipt fails without a model call. The comparator replays into a temporary
copy, validates the saved CSV before
publication, rejects foreign receipts, checks finite/ordered times, unique sessions,
commands/model/effort/config/schema, process/record correspondence and explicit
recovery archives. It revalidates D1 including historical code at `bf5ffbd` and its
Choice control. Protected sources are checked before and after. Output directories
must be new. Running the collector without `--offline` can submit missing pairs;
it is not part of offline reproduction.

TDD:15 new cases at the approved CSV/transport/report seams. Missing/duplicate/
reordered or contaminated requests; schema, stopped-session resumption, native
session reuse, corrupted CSV, extra receipts, invalid timestamps, multiple senses
and multiple occurrences, retained zero-definition contexts. Existing rarity-schema
tests still pass after extracting the shared native JSONL parser.

## Results

All209 pairs have valid native answers. **210 client process attempts**, including
one archived timeout without a final answer and one explicit retry of that pair;
no valid answer was discarded. This is a documented extra attempt beyond the209
planned distinct requests. Zero observed tools;2383 protected inputs unchanged.
Both full offline comparisons produced byte-identical CSV/report/verification files.
1329 tests passed,78 skipped,479 subtests; Ruff PASS.

The accepted processes consumed949.2s; elapsed wall time1182.3s includes timeout,
inspection and restart. Native CLI usage totals:1,319,158 input tokens,561,408 cached
input tokens,3,449 output tokens. These are reported CLI counters, not billed API
cost or independent provider attestation. D1's earlier418 calls took97.9s; different
local/cloud transports and wrappers prevent attributing this solely to the models.

**Hybrid context acceptance**, using identical spelling/POS gates:

| Method |150 eligible accepted /23|150 rejected accepted /6|150 unresolved accepted /3|50 eligible accepted /12|50 rejected accepted /6|50 unresolved accepted /3|
|---|---:|---:|---:|---:|---:|---:|
|Historical spaCy hybrid|16|1|2|5|3|0|
|D1 Choice-list|17|1|2|4|3|0|
|D1 pairs normal|7|0|1|4|1|0|
|D1 pairs reverse|8|0|1|4|1|0|
|D1 order consensus|7|0|1|4|1|0|
|Luna pairs|14|1|0|4|0|0|

Against normal D1,150 gains8 eligible contexts and loses1: two funcționare, two euro,
one caz/gentleman/amnistie/diorit recovered; martor lost. Sexual adds one acceptance
rejected by the global audit, and zirconiu removes one unresolved acceptance. On50,
tunet recovered, urni lost; the remaining otel/steel→hotel acceptance is removed.
Against Choice-list, Luna loses3 eligible150 (idiot, martor, one amnistie), with the
same rejected acceptance;50 gainsțărancă, losesurni, removes3 rejected acceptances.
Luna therefore improves over D1-pair rejection bias but does not dominate all D1
formulations on150.

The **sense axis alone** accepts19/23 eligible150 and10/12 eligible50; the hybrid
reduces these to14/23 and4/12. Existing spelling/POS gates suppress5 and6 eligible
contexts. On150: spelling blocks repartizat/chimir/zonal; POS blocks one gentleman
and one diorit. On50: spelling blocks one tunet, ceruit, two polei and one uituc;
POS blocks both uituc contexts (one overlaps spelling). Thus better semantics alone
cannot recover the full pipeline. Sense-only also accepts one rejected context in
**each** cohort and one unresolved50; zero rejected hybrid acceptances on50 is not
zero semantic error. The other gates block rănire and the unresolved ceruit.

Luna labels:59 supported,148 contradicted,2 unclear. Agreement with D1 normal:
133/209 (63.6%); reverse152/209 (72.7%); consensus133/209. Against normal,45
contradicted→supported and11 supported→contradicted pairs. These are model
transitions, not newly established correct/incorrect pair labels. Only2 explicit
abstentions and the hybrid’s rejection of all6 globally unresolved native contexts caution
against treating decisiveness as certainty.

## Cases that determine the recommendation

- **otel**: Luna rejects the hotel meaning in both steel contexts. D1 normal only
  rejected “otel inoxidabil”; its “fontă și otel” mistake persists until Luna.
- **tunet**: Luna supports the broad noise meanings in both excerpts. Only one
  becomes accepted by the hybrid; D1 spelling still blocks the poetic comparison.
- **sexual**: Luna accepts the adjective in “actului sexual”. The existing audit
  rejects the surrounding medical translation's quality. This disagreement does
  not demonstrate wrong word-sense matching; semantic validity and corpus-witness
  quality need separate evaluation.
- **martor / urni**: Luna rejects the general witness sense and figurative motion
  uses that the existing audit accepts. An overly literal reading is a plausible
  explanation, not an observed rationale: the model returned labels only.
- **țărancă**: all3 occurrences support the circular “Femeie-țărancă” and the
  narrower “Scriitoare-țărancă” candidate, but contradict both explicit rural-woman
  definitions. The excerpts do not establish that the woman writes literature.
  Correct aggregate acceptance therefore hides inconsistent candidate judgments;
  the circular child and its parent cannot certify a reliable semantic gate.

## Decision and next experiment

**No promotion of D1 or Luna as a semantic authority, and no rarity-score change.**
Luna is a useful alternative comparator: it fixes both otel cases and recovers
several D1 false rejections, but low abstention, martor/urni losses and țărancă
inconsistency rule out treating its labels as gold or training targets automatically.
Definitionless witnesses and missing contexts remain unresolved.

Next: **a bounded offline pipeline ablation using these saved outputs**, implemented
with TDD. Compare D1/Luna sense labels under the current spelling gate versus exact
occurrence-span spelling verification, keeping POS fixed. Report gains/losses and
rejected/unresolved acceptances separately150/50; do not silently count contextual
quality as sense correctness. Accompany this with a diagnostic for compound-only
candidates, circular definitions and child-supported/parent-contradicted results;
flag for abstention experiments, never auto-relabel human scores.

Freeze that policy before looking at its results. Use only existing evidence and
labels, no model calls, new human work or database writes. Evaluate whether removing
an unreliable D1 veto helps without admitting low-quality witnesses. Only after
this separation consider another model/prompt experiment; no wider rollout or D1
fine-tuning from Luna outputs is justified by this subset.
