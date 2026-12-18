# Residual audit outside the 4→3 rule

From the repository root with the project environment active

```sh
dir=docs/research/2026-12-15-d1-residual
tmp=$(mktemp -d)
PYTHONPATH=src python "$dir/replay.py" "$tmp/results"
diff -ru "$dir/results" "$tmp/results"
```

The previous study's December predictions and the saved spaCy comparison
are pinned by SHA-256. The November decisions match. The CSV selects
absolute errors ≥2 outside baseline 4. Delta is prediction minus reference.
The report also counts every non-4 form with two rejected contexts, including
those within tolerance. The context reference comes from the November 8
usage audit, independently checked against all 321 original decisions.
The spaCy category is a separate observation. Neither input establishes
what fraction of wordfreq tokens has the intended meaning.

## Reading the archived decisions

The explanations below summarize the original review notes (local
usage-evidence-2026-11-08/inputs-reviewed/reviews.csv, SHA-256
ffd80d6168430508842c6c687a86eff70c4ff7b949a4350d28257c331a58a558).
Raw passages stay local. The replay reproduces the numeric audit without
requiring these notes.

| Form | Predicted → rated | Evidence in two FineWeb contexts |
|---|---|---|
| ata | 3 → 5 | Both refer to thread, ață written without diacritics. |
| carter | 2 → 5 | Two personal names, no mechanical usage. |
| dorian | 2 → 5 | Two given names. Both pass the noun category check. |
| otel | 2 → 5 | Both refer to steel, oțel written without a diacritic. Both pass POS. |
| in | 1 → 3 | Both are the preposition în without a diacritic. |
| tara | 1 → 4 | Both refer to țară without diacritics. |
| pag | 2 → 4 | An acronym and a page abbreviation. |
| ață | 3 → 1 | Two accepted uses referring to thread. |
| drac | 3 → 1 | Two accepted uses, figurative and supernatural. |
| fulg | 3 → 1 | One damaged passage, one unresolved because local definitions are missing. |

Context decisions are diagnostic evidence only. They are unavailable as
automatic features on the full inventory. Two rejections can also occur
for correct predictions. No labels or scores changed.
