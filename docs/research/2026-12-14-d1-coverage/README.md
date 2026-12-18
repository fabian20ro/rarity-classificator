# Offline 4→3 coverage on the frozen 1,000

Replay from the repository root in the project environment

```sh
dir=docs/research/2026-12-14-d1-coverage
out=$(mktemp -d)
PYTHONPATH=src python "$dir/replay.py" "$out/results"
diff -ru "$dir/results" "$out/results"
```

Optional extraction with the local archives listed in sources.json, spaCy 3.7.5
and ro_core_news_sm 3.7.0. Use a private work directory for source texts.

```sh
work=$(mktemp -d)
PYTHONPATH=src python "$dir/prepare.py" "$archive_root" "$work"
diff "$dir/sources.json" "$work/sources.json"
diff "$dir/features.csv" "$work/features.csv"
```

The independent sample supplies wordfreq. The November native Score survival
probabilities give class masses by adjacent differences with endpoints 1 and 0.
Use the frozen full150 fit and the same distribution and document functions
as the preceding replay. Use only membership and identity for splitting.
Check control decisions after prediction. No fitted parameter changes.

Retained counts FineWeb snippets (at most two). Documents counts distinct
normalized document hashes for the best-supported compatible POS of the
exact token. compatible_by_count lists 0, 1 and 2. Context absence, alignment
failure and POS incompatibility cannot establish rarity. The signal_no_compatible_pos
bucket includes unclear alignments. Counts for signal, one_document, confirmed
and documents_only are proposed changes from 4 to 3, including hypothetical
changes for reviewed forms. No human scores are overwritten. The 950 lack
reference labels. This report does not measure their accuracy.
