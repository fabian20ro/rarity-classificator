# Native Nemotron Score with lexical senses

Run offline in the project environment from the repository root.

```sh
dir=docs/research/2026-12-18-nemotron-drops
tmp=$(mktemp -d)
PYTHONPATH=src python "$dir/compare.py" "$tmp/results"
diff -r "$dir/results" "$tmp/results"
```

[All pairs](results/pairs.csv) · [Counts and errors](results/report.json)

Keep the original instructions and valid POS in both arms. Use native
lower medians. In the [initial experiment](../2026-12-18-nemotron-diacritics/README.md)
compare pos → original for 139 forms. For the [14 recoveries](../2026-12-18-nemotron-recovered/README.md)
pos equals original and the new arm adds senses. Those 14 used a larger
context and batch than their controls. No spelling prompt, calibration or
document rule. Coverage is 132/150 (127 + 5) and 21/50 (12 + 9). Exclude
47 forms with no paired lexical evidence. The 50 were risk-selected.

Delta is with senses minus without. Severe means absolute error ≥2 against
the same human score. Fixed and introduced count crossings of that threshold.
The simulated guard retains the POS-only prediction for delta ≤ −2, with
no access to labels. Its fixed and introduced counts compare against using
senses everywhere. Pair flags compare senses against POS only.

| Source cohort | Pairs | Severe without → with | Fixed / introduced | Drops ≥2 | Fixed / introduced within drops | Severe with guard |
|---|---:|---:|---:|---:|---:|---:|
| 150 | 132 | 21 → 11 | 17 / 7 | 15 | 11 / 0 | 22 |
| 50 | 21 | 6 → 3 | 5 / 2 | 8 | 5 / 2 | 6 |
| Combined | 153 | 27 → 14 | 22 / 9 | 23 | 16 / 2 | 28 |

Both new severe errors on large drops are in the selected sample.
otel moves 4 → 1 against 5 and deretica 4 → 2 against 4. Their definitions
describe familiar concepts (lodging and cleaning). Familiarity with a concept
could mask unfamiliar spelling or vocabulary. These pairs cannot establish
the cause. Identical 4 → 2 shifts also fix napolitană and polei.

All 16 severe fixes on large drops are human levels 1–2. Across all
changes, severe errors for true L4 rise 0 → 2 of 23 and L5 rise 2 → 6 of 21.
Four new L5 errors on pilot150 are 4 → 3 (ata, boraci, cașerare, cioareci).
One-point shifts can cross the severe boundary. Avoid a blanket veto.
These descriptive results do not estimate inventory-wide performance.
