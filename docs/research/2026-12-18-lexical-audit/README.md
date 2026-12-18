# Additional Romanian lexical sources, 2026-12-18

Read-only audit of local files. First, the 61 originally missing definitions
in the Nemotron pilot. Then, the 8,132 missing from the frozen queue of 9,419.
No ratings, generated glosses, model calls, database access or score writes.

| Measure | Evaluated | Candidates |
|---|---:|---:|
| Forms | 61 | 8,132 |
| Exact heading lead | 23 | 712 |
| At least one attributed LOC-compatible sense | 14 | 552 |
| All LOC POS families covered | 12 | 550 |
| Partial POS coverage | 2 | 2 |
| No qualifying sense | 47 | 7,580 |
| Covered form/POS pairs | 16/79 | 553/8,144 |
| Distinct form/POS/sense IDs | 100 | 1,715 |

Five of 23 pilot and nine of 38 challenge forms gained a potential source.
Only the adjective is covered for mormăit and only the noun for tifos.
For trimis the noun entries cannot supply the required adjective.
Full coverage means at least one supported sense per POS family. It
does not establish that every sense is present or familiar.

For the queue, require the category shared by both retained FineWeb
documents. Noun 382/5,628, adjective 47/1,849 and verb 121/655.
Mărgărit has only noun evidence for an observed adjective. Strănut has
only adjective evidence for an observed noun. Hold both back. These checks
do not establish the sense intended by either passage.

## Sources and limitations

- Verify all 12,728 generator-rebus cache JSON files against the frozen
  October 24 ledger. Scan 12,580 successful pages with HTML. Check 104
  remaining-review and 13 consolidated-review HTML snapshots against
  their original manifests. Use only dictionary HTML, never review answers
  or assistant-authored explanations. The cache supports 13/551 forms and
  review snapshots 4/4. The overlap is three in each cohort. Only țară and
  repartiza depend exclusively on the snapshots.
- Search tree headings and bold dictionary headwords across pages, including
  pages cached for other words. Match exact normalized spelling (NFC,
  Romanian comma accents and casefold). No diacritic stripping, inferred
  inflections, redirects or variant transfers. A heading lead includes
  unsupported raw dictionary syntax. Accept only the repository's tree
  and literal MDA parsers, a nonempty definition, consistent parent chain,
  permitted LOC category, sense identifier and dictionary attribution.
  Count each form/POS/sense once across pages. Retain the source file,
  query, SHA-256, dictionary names, sense and parent IDs, POS detail,
  number, tags and definition digest in the private ledger.
- An exact lookup alone misses 13 of 14 and all 552 supported forms.
  Even searching all pages with the same Scrabble key misses 5 and 213.
  For example, DERATECARE.json carries a separate verb entry for deretica.
  Search by the actual headword. Never transfer the queried word's gloss.
- Two archived generator-rebus DEX TSV reports match 0 and 6 forms by
  original spelling across the two cohorts. They lack sense-level POS and
  source attribution. Do not count them as evidence. LOC supplies POS,
  FineWeb supplies usage, and word lists and raw mentions supply no
  verified definition. No external dictionary was fetched. Missing coverage
  is specific to these snapshots and the supported HTML structures.

## Reproduce

From the repository root with the project environment active, set archive
to the local build/d1 directory and rebus to the generator-rebus checkout.
The script requires the exact inputs in inputs.json. Keep the two detailed
CSVs per cohort private. The reports contain their SHA-256 digests.

```sh
dir=docs/research/2026-12-18-lexical-audit
out=$(mktemp -d)
for cohort in pilot candidates; do
  PYTHONPATH=src python "$dir/audit.py" "$archive" "$rebus" "$cohort" "$out/$cohort" || exit 1
  diff -u "$dir/$cohort.json" "$out/$cohort/report.json" || exit 1
done
```

The previous 1,287 usable forms were screened with a different criterion.
Recheck them to this standard before reporting uniform total coverage.
