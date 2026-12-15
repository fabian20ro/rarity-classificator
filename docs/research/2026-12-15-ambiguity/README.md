# Frozen ambiguity screen

Use all positive wordfreq rows in the December gap replay. Report the 150
and 50 cohorts separately. Flag possible underestimates only. Keep all
ratings unchanged. Compare these fixed signals without threshold search.

- For each vocabulary, another exact spelling can become the target by
  dropping Romanian diacritics only. Preserve existing marks. Compare the
  Scrabble inventory with the Romanian wordfreq best list and their union.
- POS or D1 sense conflict requires two contexts and both incompatible.
  Report saved D1 and Luna pair judgments separately where calls exist.
  Unclear, missing, or a single observation cannot establish two conflicts.
- Compare the union of spelling, POS and full D1 sense with a narrower rule
  requiring spelling plus at least one POS or D1 sense conflict. Pair results
  are descriptive only because their coverage depends on prior selection.

Count detected underestimates ≥2, flags within ±1 and flags on overestimates
≥2. The forms have already been inspected. This is exploratory diagnostics.

## Reproduction

From the repository root in the project environment

```sh
dir=docs/research/2026-12-15-ambiguity
tmp=$(mktemp -d)
PYTHONPATH=src python "$dir/replay.py" "$tmp/results"
diff -ru "$dir/results" "$tmp/results"
```

Optional extraction with the original FineWeb inventory and wordfreq 3.1.1

```sh
PYTHONPATH=src python "$dir/replay.py" "$archive_root/fineweb-2026-10-26/source/vocabulary.csv" "$tmp/alternatives.csv"
cmp "$dir/alternatives.csv" "$tmp/alternatives.csv"
```

The compact input counts distinct normalized alternatives per source for
the 200 archived forms. Only 106 have a positive frozen frequency. Repeated
POS rows count once. Preserve case folding and cedilla normalization. For
example, ață can lose both marks to become ata. The reverse is excluded.

Use spaCy category_compatibility and the saved context-axis sense_prediction
from its comparison CSV. The pair controls use d1_sense and luna_sense from
the November 14 comparison and require positive pair_calls. Context count
arrays list zero, one and two contexts in order. Only 8 forms have two
contexts with pair calls. All 106 have two spaCy and context-axis rows.
138/212 context-axis sense responses are unclear. No audit reference or
rarity rating is used to decide a flag.

## Exploratory one-level sensitivity

Delta is frozen baseline minus human rating. Raising flagged predictions
by one rescues exactly delta_minus_two and introduces exactly delta_plus_one
severe errors. This secondary calculation was added after the initial screen.
It leaves the archived ratings and predictions unchanged. It does not imply
the alternative spelling was intended in a specific passage.
