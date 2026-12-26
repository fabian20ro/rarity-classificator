# LOC6 Nemotron Decision · protocol frozen before inference

[Rehearsal manifest](manifest.json) · [LOC6 deployment gates](../../LOC6.md)

## Scope

9,641 pending IDs, 9,597 distinct spellings, 7,899 nouns, 1,651 adjectives,
91 verbs. Source is the local PostgreSQL rehearsal from PR 145. This describes
its snapshot only. Never map these IDs into a different database by position.
Rebuild with that installation's export before considering any production use.

One independent native Score request per ID. The prompt is a **new experimental**
adaptation of minimal. Keep the exact written form, case, POS and noun gender
of this entry. No reference scores, frequency, ID, examples, other POS,
definitions or validation membership. The earlier prompt sweep on POS alone
gave 51 and 27 false fives with dictionary on 150/50 versus zero with minimal.
Minimal also detected just 1/22 and 0/6 true fives. Neither result validates this
new prompt. The baseline uses wordfreq for 941 entries and assigns provisional
4 to 8,700 missing frequencies. It predicts zero fives.

Primary prediction is the first level whose cumulative probability reaches
0.5. Keep p1…p5, including p5 as a secondary ranking signal. Do not equate p5
with calibrated confidence. No cutpoint fitting, quota, score transfer between
homonyms, or automatic promotion. Unknowns, completed and inactive entries
stay outside the queue.

## Independent validation proposal

1. Freeze the sample before collecting predictions. Group case-folded NFD
   spellings without combining marks **only for sampling**. Remove all groups
   touching any non-pending ID, including retired entries. This excludes 2,194
   IDs from validation, leaving 7,447 in the sampling frame. A separate local
   cross-check found zero selected groups in the post-Muse guards file.
   Related lemmas can still overlap. No claim about model pretraining.
2. Within each stratum sort by SHA-256 of the fixed seed and group key.
   A group with any missing frequency enters the missing stratum. Take
   200 of 6,997 missing groups and 50 of 393 observed groups. Include every ID
   in selected groups, giving 251 rows (201 missing, 50 observed). Shuffle by
   a separate deterministic hash. The blind CSV exposes identity and grammar
   only. There are 227 nouns, 23 adjectives and one verb. Avoid POS-level
   conclusions for sparse classes.
3. Proposed independent reference, pending authorization. Two Romanian speakers
   unfamiliar with the predictions rate each ID separately on 1–5 using the
   rubric in the frozen question. Show only word, POS and gender, allow unsure.
   Level 4 includes specialist, regional or literary vocabulary. Reserve 5 for
   very obscure or strongly archaic use. A third blinded speaker adjudicates
   differences. Keep unresolved cases separate. Freeze the labels before
   joining predictions by ID. Report raw rater agreement, unresolved share and
   support. No new ratings requested in preparation. Without labels, separate
   corpus evidence and disagreement audits can prioritize cases only.
4. Compare the same IDs for baseline and Nemotron. Publish the entire confusion
   matrix, support for true 4 and 5, 4→5 and 5→4 counts and rates, precision
   and recall of 5 across all predictions, and paired errors of at least two
   levels avoided and introduced. Include 5→1/2/3 misses and false fives from
   1–3. Report undefined metrics as unavailable. Report strata separately,
   then weight IDs by inverse group sampling probability (6997/200 or 393/50).
   Use paired bootstrap resampling of whole groups within strata for 95%
   intervals. Generalize only to the non-overlapping frame. Report the other
   2,194 separately as unvalidated.
5. Keep the sample untouched for evaluation. If fewer than 30 adjudicated
   examples of either 4 or 5, treat the comparison as exploratory. For
   additional power extend the same hash order on unseen groups under a new
   preregistered protocol. A later high-p5 review is a separate targeted
   diagnostic. No threshold selection from these labels.

The sample tests 4/5 discrimination. It cannot supply an inventory-wide L1
reference or repair the failing Jaccard and anchor gates. Upload stays blocked.

## Reproduction from a trusted checkout

Use the private LOC6 campaign directory with inventory.csv, pending.csv,
scored and audit from the [LOC6 workflow](../../LOC6.md). Its failed quality
report is expected. Keep generated data local. Use the existing native
llama.cpp vocabulary counter with the local Decision 8B Q8_0 GGUF. Only
tokenizer metadata is needed. No server, inference or DB for preparation.

```bash
source .venv/bin/activate
root=build/rehearsal
out=build/nemotron-loc6
lib=$(brew --prefix llama.cpp)
c++ -std=c++17 -I"$lib/include" -I"$(brew --prefix ggml)/include" \
  docs/research/2026-12-18-nemotron-strict/count.cpp \
  "$lib/lib/libllama.dylib" -Wl,-rpath,"$lib/lib" -o build/count
gguf="$HOME/.lmstudio/models/netprojects/NVIDIA-Nemotron-3.5-Decision-8B-GGUF/NVIDIA-Nemotron-3.5-Decision-8B-Q8_0.gguf"
python -m classificator.loc6_nemotron prepare "$root" "$out" \
  --counter build/count --gguf "$gguf" > build/loc6-fingerprint
pin=$(cat build/loc6-fingerprint)
python -m classificator.loc6_nemotron check "$root" "$out" --manifest-sha256 "$pin"
```

The recorded manifest SHA-256 is
`4c60cc1d373d2ca34069b87a470355a56dba9a9c83c917bb7c65b37af244c252`.
New rehearsal epochs change this value. Preserve the pin separately.
Maximum 296 serialized tokens, plus 512 reserved, within 4,096. Native replay
requires the historical +106 wrapper offset. A change stops collection.
Runtime checks verify model ID and settings, not loaded weight bytes.

**Future inference only after authorization.** One already loaded local
nvidia-nemotron-3.5-decision-8b instance, parallelism 1, context and both
batch sizes 4096. Use one output directory and keep other jobs off the server.
Run collect again after interruption. verify is offline after completion.

```bash
python -m classificator.loc6_nemotron collect "$root" "$out" --manifest-sha256 "$pin"
python -m classificator.loc6_nemotron verify "$root" "$out" --manifest-sha256 "$pin"
```

Receipt keys include the manifest, ID and request digest. The shared serial
runner validates contiguous checkpoints and input tokens. It writes one receipt
at a time. Interrupted in-flight requests without receipts may need repetition.
Use run/predictions.csv only after successful full replay. A disposable simulated
run interrupted after 1,000 completed IDs resumed to 9,641 and produced
byte-identical predictions on replay. No simulated answers in the real queue.
