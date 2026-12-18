# Combined offline export, 2026-12-17

Run from the repository root in the project environment. Use a fresh output directory.

```sh
dir=docs/research/2026-12-17-combined-export
out=$(mktemp -d)
PYTHONPATH=src python "$dir/replay.py" "$out/sample"
for f in export.csv report.json; do cmp "$dir/results/$f" "$out/sample/$f"; done
```

For the inventory audit, supply the parent of the private conservative-export-2026-11-01
and fineweb-2026-10-26 archives. The script checks pinned input hashes before
and after processing and publishes the directory together.

```sh
PYTHONPATH=src python "$dir/replay.py" "$out/full" "$archive_root"
diff -ru "$dir/results" "$out/full"
```

## Decision and provenance

- A missing wordfreq value starts at 4. Move to 3 only for a calibrated D1
  level ≤3, lower_margin = (1 − q2) − q3 ≥0.10 and two distinct FineWeb
  documents supporting the same compatible POS for the exact form.
  Retained counts snippets. Documents counts compatible documents.
  When documents <2, evidence_gap distinguishes no snippet, one snippet,
  or two without a matching pair. A gap does not prove rarity.
- With wordfreq, add one level only for a remaining spelling/POS flag
  after the definite noun filter. No NER, abbreviation or CoRoLa signal
  contributes. The spelling column of the earlier comparison serves as a
  control after prediction on the 50 reviewed forms.
- Both deltas are signed differences from baseline. Automatic is the
  simulation. Final always uses the human rating when present, including
  agreements. Only automatic can be evaluated against these ratings.

| Group | D1 −1 | Spelling +1 | Final differs from baseline | Human differs from automatic |
|---|---:|---:|---:|---:|
| Reviewed 50 | 6 | 0 | 40 | 39 |
| Unlabelled 950 | 25 | 7 | 32 | 0 |

All 38 simulated changes are reproducible without CoRoLa. Only 32 survive
human priority as automatic changes. The selected 50 have 13 → 8 errors
of ≥2 levels before human priority. Accuracy on the other 950 is unknown.

## Inventory scope

Group the frozen archive by exact spelling across POS. Of 75,147 forms
(77,698 records), 200 have human priority. Of the remainder, 46,464
fallback forms lack two raw documents. Keep baseline there. Of 17,668
fallback forms with two or more raw documents, 17,474 are outside the
sample (outside_sample). First check distinct contexts and compatible POS.
Of 10,815 observed forms, 10,671 are outside the sample. First screen for
competing spellings. Raw counts give an upper bound on candidates, not a
count of missing model calls. This snapshot cannot authorize upload.
