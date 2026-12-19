# Repeated grouped validation of Nemotron risk rankings

## Protocol before replay

100 additional partitions, seeds 1 through 100. Sort by SHA-256 of
UTF-8 decimal seed, a colon and spelling, then assign round-robin to
five folds of ten forms. Both documents stay together. The original
#131 partition is a separate reproducibility check. Refit signal
selection and within-group percentile references on training data
only for every fold. Reuse all twelve rankings and the original
90% gate. No new labels or parameter tuning.

Main comparison is pct_oof versus raw unclear at ten accepted contexts.
Also report five and fifteen slots, plus direct top three pairs before
and after gating. Count false accepts found, paired wins/draws/losses,
range, mean, boundary ties and whether tie ordering can change yield.
Keep spelling then slot as the tie-break. Repeated splits measure
sensitivity to partitioning on this pilot only.

## Results

[All methods](results/summary.csv) · [Per-seed comparisons](results/runs.csv)

Mean false acceptances captured out of 15 among 72 accepted contexts.
Ranges show the observed minimum and maximum. Raw controls without fitting
always produce the same order because every round pools the same 72 votes.

| Signal | 5 slots | 10 slots | 15 slots |
|---|---:|---:|---:|
| 1 − winner | 5 | 7 | 8 |
| Raw unclear | 5 | 8 | 9 |
| Training-selected raw | 3.88 (2–4) | 6.03 (6–8) | 10.85 (10–11) |
| Fixed conditional percentile | 4.40 (4–5) | 7.64 (6–8) | 8.99 (7–10) |
| Training-selected percentile | 4.41 (4–5) | 7.55 (6–8) | 8.87 (7–10) |

At ten slots the training-selected percentile tied raw unclear 61 times
and lost 39 times. Its cutoff split a tied score 37 times. Only ten of
those ties contained both supported and unsupported votes, so changing
tie order could change the number captured in ten runs. At fifteen slots
the raw training-selected rule beat unclear in every partition. Training
selected unclear in 500/500 single-candidate fits and none_supported in
485/500 multiple-candidate fits.

At ten slots no occurrence ranking touches any of the 11 gated pairs.
At fifteen the training-selected percentile flags a correct gated pair
in 20 runs and never flags the false one. For direct three-pair review,
both raw unclear and training-selected percentiles find three errors
among 23 pre-gate confirmations and the only error among 11 post-gate
confirmations in all runs. The latter is always colora. No new evidence
of generalization. Keep the 90% gate and all scores unchanged.

The summary compares every row against raw unclear at the same budget
and population. Ties count cutoff splits and sensitive counts mixed
cutoff ties. The runs file reports training selection counts out of five
and error yields for the main comparisons. The original #131 outputs
must replay byte-for-byte before the 100 additional splits.

## Replay

From the repository root with project dependencies installed, use a fresh path.

```sh
dir=docs/research/2026-12-19-nemotron-stability
tmp=$(mktemp -d)
PYTHONPATH=src python "$dir/repeat.py" "$tmp/results"
diff -ru "$dir/results" "$tmp/results"
```
