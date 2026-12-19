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
