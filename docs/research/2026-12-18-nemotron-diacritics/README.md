# Nemotron paired evidence and spelling experiment

Frozen before collection. Four arms on the same 150 and selected 50.
Original reuses the pilot. POS removes the complete senses list including
context and restrictions, preserving all valid POS. Spelling adds the
letter-by-letter prompt and the exact character sequence. Spelling + POS
combines both. No examples, human ratings or predictions enter a request.

Primary measure is native lower-median Score errors ≥2 per cohort.
Report new and prevented severe errors, exact matches, MAE, true 4/5,
forms with definitions and competing spellings in the two frozen lexicons.
Check the previously frozen two-document rule separately. Do not select
per-word winners or promote on these development sets.

## Replay

From the repository root in the project environment, replay the paired
analysis offline. No local model or private archives are needed.

```sh
dir=docs/research/2026-12-18-nemotron-diacritics
tmp=$(mktemp -d)
PYTHONPATH=src python "$dir/compare.py" "$dir/probabilities.csv" "$tmp/results"
diff -ru "$dir/results" "$tmp/results"
```

With the private pilot directory and the new records directory, rebuild
the label-free requests and verify the projection. No network calls.

```sh
PYTHONPATH=src python "$dir/experiment.py" "$pilot" "$tmp"
PYTHONPATH=src python "$dir/compare.py" "$pilot" "$records" "$tmp/verified.csv"
cmp "$tmp/verified.csv" "$dir/probabilities.csv"
```

The requests directory contains only the 478 new, unique payloads. Keys
are SHA-256 digests of the payloads. Each record contains request, response,
start and end. LM Studio ran one local /v1/systemone request at a time,
Nemotron 3.5 Decision 8B Q8_0, llama.cpp, context and both batches 4096,
parallel 1. Pilot responses are reused for the original arm. On the 61
forms without definitions, the two POS arms reuse their matching inputs.

Each arm uses the pilot's Score decoder. Rule columns refit the same affine
calibration within five frozen grouped folds for 150 and on all 150 for
the difficult 50. For each column, fixed and introduced are relative to
the corresponding original column. Defined refers to the original input.
Competing means a different spelling in the inventory or Romanian wordfreq
can lose diacritics to yield the target. This identifies potential ambiguity,
not the cause of an individual error.

## Results

| Native Score | Severe 150 | Exact 150 | MAE 150 | Severe 50 | Exact 50 | MAE 50 |
|---|---:|---:|---:|---:|---:|---:|
| Original | 14 | 72 | 0.633 | 9 | 19 | 0.84 |
| POS only | 24 | 62 | 0.807 | 12 | 15 | 0.94 |
| Spelling | 15 | 67 | 0.673 | 14 | 14 | 1.04 |
| Spelling + POS only | 33 | 57 | 0.940 | 18 | 9 | 1.20 |

On the 127 and 12 forms with definitions, retaining the sense bundle
prevents 17 and 4 severe misses while introducing 7 and 1. Withholding
it increases the count of level 4 predictions from 66 to 99 across both samples. True level 5
misses fall from 6 to 3 and 1 to 0 without senses, but pilot level 1
misses rise from 3 to 11. Only 2 of 200 POS-only predictions are 5.
The effect includes contextual evidence and restrictions.

With available senses, the new spelling intervention fixes 2 and 1 severe
misses but introduces 3 and 6. On the 17 and 2 competing forms it fixes
only in (1→2, reference 3). The 50 have just two competing forms.
Native ata stays 3 (reference 5), tara stays 1 (4), otel moves 1→2 (5).
Without senses, ata and otel both get 4 even with the original prompt.
These examples cannot justify a routing rule. On the 38 selected forms
already missing definitions, spelling increases severe errors from 7 to 12.

The frozen two-document rule gives 10/8 severe errors with either prompt
and available senses, 11/11 with either prompt and POS only. Removing
senses loses useful 4→3 changes on zar, polei, țărancă and urni.
Keep original inputs. Only 25 forms qualify for the document rule.
Do not project this effect onto the 9,419 unlabelled inventory candidates.
