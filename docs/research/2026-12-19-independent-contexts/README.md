# Independent context inventory

**No direct offline validation of Nemotron Choice is available.**
[Coverage](results/coverage.csv) · [Context IDs and exclusions](results/inventory.csv)

## Sources and independence

The [November usage review](../2026-11-08-d1-usage-evidence.md) predates
the December pilot. It is an assistant audit of context eligibility
against the lexical inventory available then. The cohorts identify the
original 150 and 50 rarity sets. Neither is the December 50-form pilot.
All 166 spellings are outside that pilot and no snippet text matches
exactly. All come from the same FineWeb sample. Different snippets can
share a normalized source document.

| Exclusion scope | Contexts remaining | Forms | Documents |
|---|---:|---:|---:|
| Original | 321 | 166 | 257 |
| Documents in #123 | 302 | 166 | 246 |
| Documents in #123 or #128 | 300 | 166 | 244 |
| Entire #127 pool including unqueried documents | 299 | 165 | 243 |
| Also exclude unresolved reviews | 235 | 140 | 195 |
| Single aligned occurrence with a structurally compatible sense | 156 | 96 | 133 |
| Additionally exclude hostnames present anywhere in #127 | 120 | 85 | 104 |

Use the full-pool exclusion for a conservative candidate set. Starting
from 235 resolved contexts, exclude 36 without definitions, 11 without
unique alignment and 32 without compatible POS and structural binding,
in that order. This narrows the population and may remove especially
difficult negatives. The stricter hostname check is a sensitivity slice.
Document groups identify repeated documents across words. Do not treat
rows as independent replicates. Near-duplicates and shared authors may
remain.

## What can be tested

- 156 candidates have one original D1 occurrence-sense response each,
  126 eligible and 30 rejected. Only 14 have one lexical candidate
  (10 eligible, 4 rejected). Of the 156, 145 belong to the 150 cohort
  and 11 to the difficult 50. Candidate counts use the frozen November
  senses. Preserve their order and content for a future comparison.
- 60 forms have two retained contexts. Both are eligible for 44 forms,
  one for 10 and neither for six. Two eligible occurrences do not imply
  the same sense. No representative sense ID was audited. The pair
  metric and the gated colora result cannot be independently checked.
- The [D1](../2026-11-09-d1-sense-pairs.md) and
  [Luna](../2026-11-10-luna-sense-pairs.md) pair comparisons reuse
  subsets of this same review. Their per-definition decisions are not
  independent annotations. The [91 disagreements](../2026-12-14-d1-audit-91/README.md)
  have no semantic reference. The [81 new snippets](../2026-12-18-nemotron-extra-81/README.md)
  reuse pilot forms without new labels.
- Archived Nemotron [rarity scores](../2026-12-18-nemotron/README.md)
  cover the spellings but lack contextual Choice distributions.
  No matching Nemotron Choice predictions were found. D1 can support a
  separate cross-model diagnostic only. This older, previously inspected
  dataset is unsuitable for a claim of blind independent validation.

## Replay

From the repository root with project dependencies. The optional private
projection uses the original archive under build/d1. SHA-256 checks bind
the archived contexts, the two Choice campaigns and the earlier POS and
sense artifacts. Only opaque document groups and overlap flags are
exported alongside existing context IDs and decisions. No text or URLs.

```sh
dir=docs/research/2026-12-19-independent-contexts
tmp=$(mktemp -d)
PYTHONPATH=src python "$dir/inventory.py" "$tmp/results"
diff -ru "$dir/results" "$tmp/results"
# Optional private replay
PYTHONPATH=src python "$dir/inventory.py" "$archive" "$tmp/overlap.csv"
diff -u "$dir/overlap.csv" "$tmp/overlap.csv"
```
