# Nemotron Decision 8B vs D1 Omni 2B, Romanian Score

Protocol frozen before the first response. Only replace the model key in
the original Romanian ro_score requests. Use the zero-shot control on 150
and the 50 reviewed members of the 1,000 campaign. Compare native lower
median (strict cumulative >0.5), model-specific monotone affine calibration
on expected level, and the same two-document 4→3 rule with margin ≥0.10.
Use the archived five grouped folds for 150 and train on all 150 for the
selected 50. Keep wordfreq baseline and no-change cases. Primary measure
is errors of two or more levels. Check exact matches, MAE, true 4 and 5,
definition availability, and paired wins/losses. No tuning on 50, no
spelling adjustment and no upload. Native model distributions are not
estimates of correctness. Existing ratings have already been explored.

## Replay without inference

From the repository root in the project environment, use a fresh directory.

```sh
dir=docs/research/2026-12-18-nemotron
tmp=$(mktemp -d)
PYTHONPATH=src python "$dir/replay.py" "$dir/probabilities.csv" "$tmp/results"
diff -ru "$dir/results" "$tmp/results"
```

With the private D1 archive root and the saved Nemotron records, verify
identical state, questions, Score legend, D1 distribution and serial timing.

```sh
PYTHONPATH=src python "$dir/replay.py" "$root" "$records" "$tmp/check.csv"
cmp "$dir/probabilities.csv" "$tmp/check.csv"
```

In report.json, fixed and introduced are paired severe errors. Each Nemotron
method compares to its D1 counterpart. D1 methods compare to baseline.
Defined means at least one non-empty definition in the actual request.
Definition availability differs between groups. This is observational.

LM Studio, netprojects Q8_0, llama.cpp, one parallel slot, 4096 tokens
each for context, evaluation and physical batch. One preliminary request
at a physical batch of 512 failed before inference. No input truncation.

## Results

| Method | Severe 150 | Exact 150 | Severe 50 | Exact 50 |
|---|---:|---:|---:|---:|
| wordfreq + fallback | 11 | 87 | 13 | 10 |
| D1 native | 43 | 27 | 7 | 18 |
| Nemotron native | 14 | 72 | 9 | 19 |
| D1 affine | 34 | 29 | 5 | 13 |
| Nemotron affine | 15 | 63 | 11 | 15 |
| D1 two documents | 11 | 85 | 8 | 11 |
| Nemotron two documents | 10 | 86 | 8 | 10 |

Native Nemotron fixes 35 large D1 misses and introduces 6 on 150.
On the selected 50 it fixes 5 and introduces 7. True L5 severe misses
fall from 18 to 6 of 22 and 6 to 1 of 6. Only one true L5 receives
exactly 5 across both groups. 20 receive 4. Native otel gets 1 against 5.

Without definitions, native errors are 14 → 3 of 23 and 5 → 7 of 38.
With definitions they are 29 → 11 of 127 and 2 → 2 of 12. Among forms
meeting the actual fallback and two-document gates there are only 8 and
17 observations, including zero and 11 without definitions respectively.
The Nemotron rule fixes zar on 150 and five severe baseline misses on 50.
It introduces no new severe baseline errors in either sample. This is too
little evidence to project gains across all 9,419 candidates.

Successful requests took 418 seconds in total, median 1.63 seconds.
Do not infer model-wide Romanian language ability from these two samples.
