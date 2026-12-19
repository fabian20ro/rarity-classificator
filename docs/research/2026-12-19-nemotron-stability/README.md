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
