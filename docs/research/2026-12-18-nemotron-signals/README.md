# Exact frequency and alternative spellings on 153 paired forms

Replay offline from the project root using the project Python environment.

```sh
dir=docs/research/2026-12-18-nemotron-signals
tmp=$(mktemp -d)
PYTHONPATH=src python "$dir/compare.py" "$tmp/results"
diff -r "$dir/results" "$tmp/results"
```

[Form ledger](results/pairs.csv) · [All simulations](results/summary.csv)

Use the [153 pairs](../2026-12-18-nemotron-drops/README.md), frozen exact
Romanian wordfreq values and [alternative counts](../2026-12-15-ambiguity/README.md).
Keep the defined native prediction unless the transition and signal both
match. Then restore the prediction without senses. Scores and labels remain
unchanged in the source files. Evaluate 4 → 3 and drops ≥2 separately and
together. All other transitions keep the defined prediction.

- absent means no exact entry after NFC, cedilla normalization and case folding.
  46/132 and 19/21 are absent. Missingness does not establish rarity.
- low means positive frequency strictly below one per million. The local
  Romanian best list starts at 1.023 per million. No support for this test.
  Consequently weak (absent or low) equals absent here.
- competitor means a distinct inventory or wordfreq spelling can become
  the target by removing Romanian diacritics only. Existing marks must match.
  inventory and lexicon are the separate source flags. A collision does
  not prove which word was intended. No threshold fitting.
- avoided means absolute error ≥2 becomes ≤1. lost counts the reverse.
  severe_after covers the entire paired cohort. exact_gain is the net
  change in exact matches. Form flags describe potential reversions only.

| Scope and trigger | Pilot reverted | Avoided / lost | Selected reverted | Avoided / lost |
|---|---:|---:|---:|---:|
| 4 → 3 always | 19 | 4 / 2 | 2 | 0 / 0 |
| 4 → 3 absent | 13 | 3 / 0 | 2 | 0 / 0 |
| 4 → 3 competitor | 2 | 1 / 0 | 0 | 0 / 0 |
| 4 → 3 either | 15 | 4 / 0 | 2 | 0 / 0 |
| ≥2 absent | 3 | 0 / 1 | 7 | 1 / 5 |
| ≥2 competitor | 5 | 0 / 4 | 1 | 1 / 0 |
| ≥2 either | 7 | 0 / 5 | 8 | 2 / 5 |

At 4 → 3 the union protects four true L5 forms. It preserves corrections
on ie and marfă. Pilot exact matches rise by four net. On the selected
sample both triggers are missing-frequency cases from the recovered arm,
lamelă and mormăit. Both lose exact matches but stay within one level.
The wordfreq-only competitor for as makes an existing severe miss worse
(3 → 4 against 1). The inventory also flags ata, which benefits. This
distinction is post hoc. The only other severe transition benefits come
from missingness (boraci, cașerare, cioareci).

Applying the union to both scopes yields 12 and 6 severe errors versus
11 and 3 with definitions. Keep the 4 → 3 signal exploratory. The selected
cohort has just two such drops and no true L5 among them. Neither the
cohorts nor the recovered arm constitute independent confirmation.
