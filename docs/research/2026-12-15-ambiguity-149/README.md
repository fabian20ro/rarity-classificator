# Frozen spelling and POS screen on the 1,000

Select positive wordfreq rows only. Flag a form if an alternative in
either vocabulary can lose Romanian diacritics to yield the exact target
and at least one retained spaCy category is incompatible. Missing or
unclear POS does not count. Use the POS branch of the previous narrow
screen because the full sense axis is unavailable here.

Separate the five reviewed controls from the other 144. Compare flagged
and unflagged forms against baseline using archived GPT, calibrated D1
and Qwen where available. Report estimates at least two levels higher,
and the change in absolute disagreement under a hypothetical +1.
Only reviewed rows have error metrics. No refitting or score writes.

## Replay

From the repository root in the project environment

```sh
dir=docs/research/2026-12-15-ambiguity-149
tmp=$(mktemp -d)
PYTHONPATH=src python "$dir/replay.py" "$tmp/results"
diff -ru "$dir/results" "$tmp/results"
```

Optional extraction with wordfreq 3.1.1 and the archived files listed in
replay.py. The private comparison.csv comes from the work directory of the
[1,000-form POS extraction](../2026-12-14-d1-coverage/README.md).

```sh
PYTHONPATH=src python "$dir/replay.py" "$archive_root" "$work/comparison.csv" "$tmp/evidence.csv"
cmp "$dir/evidence.csv" "$tmp/evidence.csv"
```

All 149 rows have two retained contexts. Alternatives count distinct spellings
in the inventory and the Romanian best list. Human levels, cohort and judge
estimates play no role in the flag. The five reviewed results match the
previous screen. Only these five contribute to severe and severe_after.

Closer and farther compare baseline + 1 with baseline against each available
estimate. For unflagged controls the same hypothetical move is applied only
to measure direction. No scores are applied. Qwen covered a selected subset.
Agreement between models is not evidence of independence or accuracy.

After seeing the flags we also counted incompatible noun contexts with
Definite=Def on every matched occurrence. This diagnostic never changes
selection. The observation can reflect a genuine inflected noun, a noisy
passage or a tagging error. It cannot certify the intended sense.
