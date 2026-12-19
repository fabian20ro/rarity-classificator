# Fixed-budget triage of accepted Nemotron choices

## Protocol before replay

Exploratory follow-up to #129. The same 50 forms informed the hypothesis.
No independent holdout. Use only #123's original 100 contexts.

- Primary budget 10 of 72 accepted occurrences. Sensitivity at 5 and 15.
  Rank by descending risk. Break ties by word then slot.
- Controls are 1 minus winning probability, P(unclear), P(none_supported)
  and their non-vote sum. The fixed #129 rule uses P(unclear) for one
  candidate and P(none_supported) otherwise.
- Group five folds by sorting the 50 spellings by SHA-256 of UTF-8 bytes
  and distributing round-robin. For each held-out fold, select between
  unclear and none_supported by training AUC separately in each candidate
  stratum. Default to unclear on a tie or missing class. Pool held-out
  raw scores for a single queue per method. No fitting on held-out labels.
- Report unsupported occurrences found versus supported occurrences
  flagged. A positive choice on a supported context counts as supported
  even if a different representative ID was chosen.
- Separately count confirmations affected if flagged votes abstain,
  for both the original 23 shared choices and the 11 passing 90%.
  Also rank those pairs directly by maximum member risk at a separate
  budget of three forms. Use the original same-sense relation as reference.
  No new reviews, threshold changes or score writes.

## Replay

From the repository root with project dependencies installed, use a fresh output directory.

```sh
dir=docs/research/2026-12-19-nemotron-risk
tmp=$(mktemp -d)
PYTHONPATH=src python "$dir/risk.py" "$tmp/results"
diff -ru "$dir/results" "$tmp/results"
```

[Held-out scores](results/votes.csv) · [Training choices](results/fits.csv) ·
[Occurrence budgets](results/budgets.csv) · [Direct pair rankings](results/pairs.csv)

## Findings

False acceptances captured out of 15, with 57 supported acceptances
competing for the same slots. The remaining slots contain supported uses.

| Signal | 5 slots | 10 slots | 15 slots |
|---|---:|---:|---:|
| 1 − winning probability | 5 | 7 | 8 |
| Unclear | 5 | 8 | 9 |
| None supported | 4 | 5 | 6 |
| Sum of non-votes | 4 | 6 | 8 |
| Fixed by candidate count | 4 | 6 | 11 |
| Selected in training folds | 4 | 6 | 11 |

Every fold selects unclear for one candidate and none for multiple.
One single-candidate training split contains just one error. AUC within
each stratum does not establish that the raw scores are comparable
across strata. With ten slots, unclear adds simpatiza, petardă and
flirta but misses ședea and sădi relative to the winner control.
The original reference for petardă slot 1 is inconclusive.

If ten flagged votes abstained, unclear would remove five false and
one correct shared confirmation before the 90% gate. The winner control
would remove two false and zero correct. No occurrence queue through
15 slots touches any of the eleven gated pairs.

Ranking the gated pairs directly, the conditional signal puts colora
first and unclear puts it second. Winner uncertainty misses it in the
top three. The other ten pairs are supported. One negative example
cannot validate a general rule. No operational change or actual review.
