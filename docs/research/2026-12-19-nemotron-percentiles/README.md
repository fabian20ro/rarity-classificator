# Within-group percentile ranking

Follow #130 with the identical five grouped folds, frozen occurrence
budgets 5/10/15 (primary 10), and three direct pair reviews per population.
Include all six raw methods and their percentile counterparts. Primary
comparison is training-selected conditional risk (oof) versus its raw score.

For each held-out occurrence, use accepted training occurrences from the
same candidate stratum only. Score = (number below + half the number tied)
divided by training size. For oof, apply the current training fold's signal
to both sides of the comparison. Never use other folds' fitted predictions
as training scores. Break ranking ties as in #130 by spelling then slot.
Keep the 90% gate on original probabilities. Pair risk is the maximum of
the two member scores. No labels or thresholds change.
