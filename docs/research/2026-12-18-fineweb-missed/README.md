# Additional FineWeb witnesses for missed semantic confirmations

[All 50 form counts](counts.csv) · [11 missed pairs](missed.csv)

The 2020–2024 primary sample contains enough additional documents for
11/11 missed forms **by count alone**. The extractor retained only two
snippets per form. No additional snippets are in concordances.csv.
There are 322 extra form-document pairs, including 162 for ajusta.
A document may contribute to several forms.

## Method

Replay the verified #123 choices and #122 relation labels. Of 21 shared
audit positives, 10 pass the #124 inclusive 90% rule. The remaining 11
match #125's missed set. Assume a new pair may reuse one qualifying
document and must select the same positive ID twice. This is a feasibility
bound. No semantic decisions were made on unseen text.

- One additional match each for fitil, gheată, știulete, vișin and suav.
  For vișin the reusable choice is S2, distinct from the representative
  S1 in the audit. The task measures the shared relation.
- Two each for șnur, ajusta, grepfrut, griș, gulaș and opina.
- At least 17 new matching snippets in total. Requiring each new document
  to come from a different host outside both saved hosts leaves 10/11.
  Opina has four documents from three hosts, with two hosts already used.
  The two unsaved documents might still come from different hosts.

Count each exact normalized spelling once across inventory IDs. Subtract
the two distinct saved text hashes and their distinct hostnames from the
corresponding totals. Deduplication uses normalized text within the primary
slice. Exclude the older sample. Hostnames do not ensure independent authors.
Neither POS nor sense nor likely recovery rate follows from these counts.

## Replay

From the repository root with project dependencies installed, use new paths.

```sh
dir=docs/research/2026-12-18-fineweb-missed
tmp=$(mktemp -d)
PYTHONPATH=src python "$dir/availability.py" "$tmp/missed.csv"
diff -u "$dir/missed.csv" "$tmp/missed.csv"
# Optional private replay with archive pointing to build/d1
PYTHONPATH=src python "$dir/availability.py" "$archive/fineweb-2026-10-26/source" "$tmp/counts.csv"
diff -u "$dir/counts.csv" "$tmp/counts.csv"
```
