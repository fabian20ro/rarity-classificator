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
