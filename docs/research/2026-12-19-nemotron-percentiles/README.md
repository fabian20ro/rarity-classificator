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

## Results

[Scores](results/votes.csv) · [Fits](results/fits.csv) ·
[Occurrence budgets](results/budgets.csv) · [Direct pair rankings](results/pairs.csv)

False acceptances found among 15 errors in 72 accepted contexts.
Each cell shows raw → within-group percentile.

| Signal | 5 slots | 10 slots | 15 slots |
|---|---:|---:|---:|
| 1 − winner | 5 → 4 | 7 → 7 | 8 → 8 |
| Unclear | 5 → 4 | 8 → 8 | 9 → 9 |
| None supported | 4 → 3 | 5 → 5 | 6 → 7 |
| Sum | 4 → 4 | 6 → 6 | 8 → 8 |
| Fixed conditional | 4 → 4 | 6 → 8 | 11 → 10 |
| Training-selected conditional | 4 → 4 | 6 → 8 | 11 → 10 |

All folds selected unclear for a single candidate and none_supported for
multiple candidates. At ten slots, the conditional queue changes from
two single-candidate contexts to five. It adds flirta 1 and pneu 1
(both unsupported) and cerși 1 (supported), removing debil 1 and both
gulaș contexts (all supported). Eight of ten flagged are unsupported,
matching raw unclear. At five slots the spelling tie-break picks cerși
before flirta and pneu at 18/19. At ten and fifteen the conditional
cutoffs have no tie. Percentiles are stored as exact fractions on [0,1].

If the ten flagged conditional votes abstained, six false and zero
correct shared confirmations would be removed, versus three false
and one correct with raw scores. No occurrence ranking up to 15 slots
affects any of the 11 pairs passing 90%. When ranking pairs directly,
the conditional top three capture 3/3 false among the 23 shared pairs
versus 2/3 raw. Among the gated pairs colora moves from first to second,
still the only false confirmation. These results reuse the selected
pilot that inspired the rule. No independent validation or score changes.

## Reproduction

Run offline from the project root with project dependencies installed.

```sh
dir=docs/research/2026-12-19-nemotron-percentiles
tmp=$(mktemp -d)
PYTHONPATH=src python "$dir/replay.py" "$tmp/results"
diff -ru "$dir/results" "$tmp/results"
```
