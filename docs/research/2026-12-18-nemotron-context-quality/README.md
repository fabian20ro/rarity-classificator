# Context quality before 90% confidence

Exploratory protocol on the same 50 selected pairs. Prior outcomes known.
Primary filter requires both documents to pass the existing surface checks
(flags1 and flags2 in the frozen simulation). A stricter variant also
requires enough text in each target window (existing _enough_text rule,
at least five words and 30 letters). For repeated hits require all windows
to pass. Keep lexical restrictions, host identity and audit labels out of
both filters. No replacement snippets or new choices.

Report each filter alone and before the fixed inclusive 0.90 cutoff on
both documents. Count abstentions among the original 23 shared choices
and additional losses versus probability alone. Score against the same
21 audit positives. Separately check coverage of the 11 noisy snippets.

## Results

[Comparison](results/comparison.csv) · [First reason for abstention per pair](results/ledger.csv)

| Filter | Blocked snippets | Noise caught / 11 | False removed / 9 | Correct lost / 14 | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|
| None | 0 | 0 | 0 | 0 | 14/23 | 14/21 |
| Surface | 1 | 0 | 0 | 0 | 14/23 | 14/21 |
| Strict | 8 | 1 | 1 | 1 | 13/21 | 13/21 |
| 90% alone | 0 | 0 | 8 | 4 | 10/11 | 10/21 |
| Surface then 90% | 1 | 0 | 8 | 4 | 10/11 | 10/21 |
| Strict then 90% | 8 | 1 | 8 | 4 | 10/11 | 10/21 |

Blocked snippets count quality decisions across all 100. Surface flags
only fitil slot 2. Strict catches one noisy slot (liană 2), outside the
23 shared choices. It removes petardă (false) and gulaș (correct) before
confidence removes another seven false and three correct pairs. Both
already abstain at 90%. The same eleven words remain under all three
90% policies, including colora. Nine match both representative IDs.

Surface integrity and window length miss coherent-looking noise.
No evidence of incremental benefit here. No rarity decisions or uploads.

## Reproduction

Run from the root with project dependencies. Public replay needs only
the committed flags and length checks, pinned by SHA-256, plus the
verified #124 inputs. The optional extraction takes the private build/d1
archive. No snippet text, URLs or document identifiers are published.

```sh
dir=docs/research/2026-12-18-nemotron-context-quality
tmp=$(mktemp -d)
PYTHONPATH=src python "$dir/quality.py" "$tmp/results"
diff -ru "$dir/results" "$tmp/results"
# Optional private input verification
PYTHONPATH=src python "$dir/quality.py" "$archive" "$tmp/features.csv"
diff -u "$dir/features.csv" "$tmp/features.csv"
```
