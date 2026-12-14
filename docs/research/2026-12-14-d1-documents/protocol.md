# Confirmation by document, offline protocol

Freeze the December distribution arm from the selective study. Repeat unchanged
on November as sensitivity only. Same 150 grouped out-of-fold predictions and
50 selected cases with calibration fitted on 150. No new fitting or tuning.

Only baseline 4 with distribution 3 can move to 3. Compare baseline, this
signal alone, at least one document, and primarily two distinct normalized
FineWeb document hashes with the same compatible spaCy category and literal
token. Reject ambiguous alignments. Ignore audit, sense and reference labels
in selection. Distinct content does not guarantee independent authorship.
No evidence means keep baseline. Count coverage before comparing severe
errors and excess beyond ±1, including true 1/4/5. Require the existing
no-regression gate against baseline and report lost fixes vs signal.
No automatic promotion.

## Provenance and replay

documents.csv projects the four named columns of the local optional-document-evidence-2026-11-14/contexts.csv
(SHA-256 3b61a44622a24d1a4e684a71cf01855cc7811889806b910dc7e48152acbde3f2).
Recomputed all 321 context IDs using the usage_evidence canonical JSON
before discarding snippets, URLs and audit fields. FineWeb hashes normalized
document text with collapsed whitespace. Token identity uses the stored
normalized spelling, including Romanian diacritics. Counts take the maximum
over compatible categories per form. No sense or grammatical restrictions inferred.
Coverage arrays count zero, one and two or more documents in order.
The additional documents_only control is exploratory, added after seeing
the primary comparison. It moves every baseline 4 with two witnesses to 3.

From the repository root, with the project environment active

```sh
dir=docs/research/2026-12-14-d1-documents
tmp=$(mktemp -d)
PYTHONPATH=src python "$dir/replay.py" "$tmp/results"
diff -ru "$dir/results" "$tmp/results"
```
