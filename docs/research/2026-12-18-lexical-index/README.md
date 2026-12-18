# Exact Romanian lexical index

Private CSV export for the 9,419-form queue and a separate index for the
61 reviewed forms originally missing senses. No scores, network, inference
or database writes. No change to production inputs or promotion gates.

## Replay

Set archive to build/d1, rebus to the local generator-rebus checkout.
Use the project Python environment from the repository root. The verified
candidate ledger is the previous [audit](../2026-12-18-lexical-audit/README.md)
output at lexical-audit-2026-12-18/verified/candidates under the archive.

```sh
dir=docs/research/2026-12-18-lexical-index
work=$(mktemp -d)
export PYTHONPATH=src
python "$dir/prepare.py" "$archive" "$rebus" "$work/scan"
python "$dir/replay.py" "$archive" "$work/scan" "$work/index"
diff -u "$dir/report.json" "$work/index/report.json"
```

Preparation checks source ledgers, all page hashes, LOC and frozen queues.
Replay checks the saved scan and input digests before and after generation.
Both stages require fresh output directories. Reuse an existing verified
scan for offline replays. Keep dictionary text, individual source ledgers
and all intermediate files local.

## Lookup

- decisions.csv retains all queue forms and inventory IDs. Filter on
  reason=accepted for a sense compatible with the observed POS. Use the
  exact word and observed POS to find those entries in queue/senses.csv.
- forms.csv lists required, covered and missing LOC families. A lexical
  entry may be valid even when it cannot support the observed category.
  The separate pilot directory has no two-document eligibility filter.
- Join senses.csv and sources.csv on (word, pos, sense_id). Each unique
  sense retains heading, detailed POS, definition, context with ancestors,
  direct parent, number scope, inherited tags and definition digest.
  Source rows retain lookup spelling, archive, filename, page digest and
  dictionaries. Multiple sources can support the same sense.
- excluded.csv records rejected witnesses. Conflicting definitions,
  parent chains or restrictions quarantine the entire key and unresolved
  descendants. Exact spelling uses NFC, casefold and cedilla normalization.
  The lookup spelling never licenses a different heading.
- The observed POS comes from the frozen pair of spaCy observations.
  Category agreement does not prove sense identity or morphology in a
  passage. The index covers supported HTML structures and literal entries.
  No inflection, variant or redirect expansion.

## Frozen results

| Queue cohort | Forms | Exact heading + observed POS in LOC | Also require explicit noun gender overlap |
|---|---:|---:|---:|
| Previously usable | 1,287 | 1,223 | 1,220 |
| Recovered by the audit | 550 | 550 | 550 |
| Remaining | 7,582 | 0 | 0 |
| Total | 9,419 | 1,773 | 1,770 |

The 550 comprise 382 nouns, 47 adjectives and 121 verbs. All required
POS families are covered for these forms. Two previous entries have
partial coverage. The observed POS suffices for this count only.

For stricter lookup, keep accepted rows and require gender_check=match
on each noun sense. Gender codes come from the original LOC table,
including MF for masculine or feminine. gender_match=0 on the form means
no noun sense matches despite POS support. A matching form can still have
incompatible senses. Across all queue noun senses, 3,250 match, 26 disagree
and one lacks explicit gender. Keep number limits and usage tags attached.
This filter does not establish agreement with a specific occurrence.

The 4,908 sense keys and 6,128 source links include other valid POS.
The separate pilot covers 14/61 forms, 100 keys and 157 links.
See [report.json](report.json) for file digests and exclusion counts.
