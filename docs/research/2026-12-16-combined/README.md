# Combined offline diagnostic

Rules fixed before scoring. Development data previously inspected. No threshold
search. Use all 106 positive wordfreq forms with existing ratings (101 pilot,
5 selected), and 144 additional unlabelled forms for coverage only.

- Use the original lowercased FineWeb snippets. Count a name when an exact
  token overlaps a PERSON or ORGANIZATION span in both distinct documents.
- For 2–5 letter targets, count a possible abbreviation when immediately
  followed by a period in both documents, or followed by a parenthesized
  expansion whose component initials reproduce the token in one document.
  Score each context once. Sentence endings can mimic abbreviations.
- Separately test a noncommercial CoRoLa control. Require ≥10 occurrences
  and ≥80% initial capitals for a name signal or ≥80% all capitals on
  2–5 letter forms for an acronym signal. Use exact normalized spelling.
  These conservative thresholds are exploratory. Keep case data private.
- Compare baseline, frozen relaxed D1 4→3, then add the remaining spelling
  + POS flags after the definite noun filter. Add the union of name and
  abbreviation flags, then the optional case control. Raise by one at most
  once on positive wordfreq forms. No changes on missing frequency beyond
  the frozen 4→3 rule. Report paired severe errors, exact matches and excess
  beyond ±1, including true 5. No automatic promotion.

## Provenance and replay

FineWeb normalizes text with _lexeme before retaining snippets. All 500
selected snippets lack uppercase characters. Punctuation survives, including
sentence-final periods. No original documents were retained in the local
FineWeb sample. The wordfreq lookup supplies aggregate frequencies without
the original passages. The local CoRoLa ZIP includes corola_word_freq_all.tsv
with original token case but no sentence context.

From the project environment, reproduce both public CSVs and a report
without the optional CoRoLa columns

```sh
dir=docs/research/2026-12-16-combined
tmp=$(mktemp -d)
PYTHONPATH=src python "$dir/replay.py" "$tmp/public"
cmp "$tmp/public/flags.csv" "$dir/results/flags.csv"
cmp "$tmp/public/predictions.csv" "$dir/results/predictions.csv"
```

For the complete aggregate report, supply the existing archive for
noncommercial research. Vasile Păiș (2022),
[CoRoLa Frequency Lists v1](https://zenodo.org/records/7091535),
[CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/).
Per-token counts and case-derived row results stay private.

```sh
PYTHONPATH=src python "$dir/replay.py" "$tmp/full" "$archive_root/corola-2026-10-28/corola_frequencies.zip"
diff -ru "$dir/results" "$tmp/full"
```

Optional sequential CPU extraction with spaCy 3.7.5, ro_core_news_sm
3.7.0 and the archived inputs from the usage and coverage studies

```sh
PYTHONPATH=src python "$dir/extract.py" "$archive_root/usage-evidence-2026-11-08/package/contexts.csv" "$work/contexts.csv" "$tmp/contexts.csv"
cmp "$tmp/contexts.csv" "$dir/contexts.csv"
```

The predictions CSV uses relaxed as the control for all signal arms.
Spelling includes the POS check and the prior definite noun filter.
Name and abbreviation are individual additions to relaxed. Combined uses
all three signals. The optional case arm adds case alone to relaxed and
with_case adds case to combined. A flagged baseline underestimate of three
levels remains severe after +1. The 144 unlabelled rows only measure reach.
