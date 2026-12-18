# Nemotron confidence on the frozen 50 pairs

Exploratory protocol fixed after seeing #123 counts, before sweeping probabilities.
Only filter the 23 pairs with the same positive choice in both documents.
Require both winning probabilities ≥ t for t in 0.50, 0.60, 0.70, 0.80,
0.90, 0.95, 0.99. Independently test winner minus strongest alternative
(including unclear and none_supported) ≥ 0.10, 0.20, 0.30, 0.40, 0.50
in both documents. No combining or fitting. Below threshold means abstain.
Compare false confirmations removed and correct confirmations lost against
#122's same-sense relation. Also count matches on both exact IDs.
Recall denominator stays at all 21 audit positives. No rarity inference.

## Replay

From the repository root with project dependencies installed, use a fresh output directory.

```sh
dir=docs/research/2026-12-18-nemotron-confidence
out=$(mktemp -d)
PYTHONPATH=src python "$dir/sweep.py" "$out/results"
diff -ru "$dir/results" "$out/results"
```

The #123 replay validates both frozen inputs and decodes all 100 choices.
[Ledger](results/ledger.csv) records the weaker probability and narrower
margin independently. [Sweep](results/thresholds.csv) includes the
unfiltered row (cutoff 0). The 27 original non-confirmations never change.

| Minimum probability | False removed / 9 | Correct lost / 14 | Precision | Recall |
|---|---:|---:|---:|---:|
| 0 or .50 | 0 | 0 | 14/23 | 14/21 |
| .60 or .70 | 2 | 0 | 14/21 | 14/21 |
| .80 | 5 | 2 | 12/16 | 12/21 |
| .90 | 8 | 4 | 10/11 | 10/21 |
| .95 | 8 | 6 | 8/9 | 8/21 |
| .99 | 9 | 10 | 4/4 | 4/21 |

Margins .30 and .40 remove the same two errors as probability .60
(pneu and scruta). Margin .50 also loses grepfrut. At probability .90,
grepfrut, gulaș, suav and vișin abstain. Of the two relation matches
with different representative IDs, vișin drops out and imunizare stays
even at .99. Thus only nine of eleven retained pairs at .90 match both
audit IDs exactly, and three of four at .99.

The noisy first colora snippet scores .9664, so raising .90 to .95
only costs paner and tria. These Choice scores are uncalibrated.
Treat .90 as a hypothesis for separate validation. Keep automatic
promotion disabled. No scores or operational thresholds changed.
