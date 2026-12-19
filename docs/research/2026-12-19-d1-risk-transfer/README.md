# Frozen risk rankings on D1

## Protocol before replay

Use the #133 proxy set of 156 and its nested 120-context new-host slice.
Reuse the original D1 occurrence choices, excluding non-votes from the
queue but counting them in coverage. A false acceptance is a positive
sense choice on a rejected context. No sense-ID or pair accuracy claim.

Use #130–132 budgets 5, 10 (primary), 15. Primary comparison is raw
unclear versus one minus winner probability. Include none_supported,
non-vote sum and the fixed conditional signal (unclear with one candidate,
none_supported otherwise). Transfer #131 midrank percentiles using the
72 accepted Nemotron pilot votes as the frozen training reference within
each candidate group. Fit the training-selected variant once on that
pilot only. Never fit, recalibrate or select a threshold on D1 labels.
Order by descending risk then spelling and context ID. Report cutoff ties,
yield bounds over tied choices and exposure of positive votes ≥90%.
The original eligibility audit has no independent representative IDs.

## Results

[Coverage](results/coverage.csv) · [All budgets](results/budgets.csv) ·
[Contexts and exact scores](results/contexts.csv)

| Sample | Accepted | False accepts | Supported non-votes | Highest positive vote |
|---|---:|---:|---:|---:|
| All 156 | 101 | 14 | 39 | 70.16% |
| New hosts 120 | 71 | 11 | 34 | 70.16% |

No positive vote passes the Nemotron 90% gate. Among the 156 contexts
D1 accepts all 14 single-candidate cases, including all four rejected
in the audit. On multiple candidates it accepts 87/142, including ten
false accepts. The 120 are nested, so their errors overlap the 156.
The control measures eligibility against the November assistant review,
regardless of which candidate ID the model selected.

### False acceptances found

| Signal | 156 at 5 / 10 / 15 | 120 at 5 / 10 / 15 |
|---|---:|---:|
| 1 − winner | 2 / 3 / 4 | 2 / 4 / 5 |
| Unclear | 1 / 2 / 4 | 1 / 2 / 4 |
| None supported | 2 / 3 / 3 | 2 / 3 / 3 |
| Sum | 2 / 2 / 4 | 2 / 3 / 4 |
| Conditional raw | 0 / 1 / 2 | 1 / 1 / 2 |
| Conditional percentile | 0 / 2 / 4 | 2 / 4 / 4 |

The training-selected rule matches the fixed rule in both groups.
At ten slots, winner uncertainty flags three distinct erroneous forms
in the full sample and four on new hosts. Unclear finds rănire and
columbian in both. The conditional percentile flags two otel contexts
in the full sample. A 14-way tie at the cutoff permits zero to four
errors. In the new-host slice it finds four errors across only two
forms (otel and rănire, twice each). The ten tied slots fit exactly.
The source reference compresses 49/101 conditional scores to 38/43.
Do not infer a robust advantage from alphabetical tie order.

In the ledger slot is the original context ID. Non-votes have empty
risk fields. In budgets, supported counts eligible contexts flagged,
tie indicates a split score block, minimum and maximum vary only the
ordering within that block. Strong counts positive votes at least 0.90.
No actual review, threshold change or scoring update occurred.

## Replay

From the repository root with project dependencies installed, use a fresh path.

```sh
dir=docs/research/2026-12-19-d1-risk-transfer
tmp=$(mktemp -d)
PYTHONPATH=src python "$dir/transfer.py" "$tmp/results"
diff -ru "$dir/results" "$tmp/results"
```
