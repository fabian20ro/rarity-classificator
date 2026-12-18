# Strict queue simulation

Replay offline from the project root using the private build/d1 archive
and the project Python environment. No server, inference or DB access.

```sh
dir=docs/research/2026-12-18-nemotron-simulation
tmp=$(mktemp -d)
PYTHONPATH=src python "$dir/simulate.py" "$archive" "$tmp/results"
diff -u "$dir/report.json" "$tmp/results/report.json"
```

The [report](report.json) binds all.csv, large.csv and triggers.csv by
digest. Keep the CSVs local. They include document hashes and simulated
predictions. No output is an upload candidate.

Replay all 2,277 [archived responses](../2026-12-18-nemotron-strict-run/README.md).
Verify every inventory ID against the frozen baseline and exclude reviewed
forms. All 1,768 lack exact wordfreq. Keep 4 only for defined 3 with
control 4, otherwise retain the defined score. Missing controls outside
defined 3 are intentional. Distances below are relative to the frozen
fallback level 4. No human labels exist here.

| Variant | 1 | 2 | 3 | 4 | 5 | Changed | Distance ≥2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Fallback | 0 | 0 | 0 | 1,768 | 0 | 0 | 0 |
| Defined | 50 | 760 | 509 | 446 | 3 | 1,322 | 810 |
| Guarded | 50 | 760 | 147 | 808 | 3 | 960 | 810 |

Each of the 3,536 saved FineWeb snippets must match its spaCy document,
exact span and POS. Distinct hashes do not ensure independent sources.
For repeated occurrences, require exact alignment throughout. A lemma
match needs at least one aligned hit per document. Window warnings use
the existing occurrence quality checks. Spelling is any competitor in
either frozen vocabulary, including on missing-frequency forms. Examine
only senses of the observed POS for usage and number diagnostics.

| Overlapping diagnostics | Large jumps | 4 → 3 triggers |
|---|---:|---:|
| Total | 810 | 362 |
| Alternative spelling | 28 | 6 |
| At least one document lacks a matching lemma | 55 | 20 |
| Window quality warning | 12 | 12 |
| Same hostname | 9 | 4 |
| All relevant senses marked rare, old or regional | 4 | 7 |
| Any number restriction | 18 | 6 |
| At least one of these flags | 120 | 49 |

These are exploratory flags. A number restriction may be satisfied.
A different predicted lemma can reflect tagger error. The four marked
large jumps are glăsuire, soață, rezona and prier. Both prier snippets
describe a traditional month name. A mention can explain an unfamiliar
term. Both contor snippets concern weight-loss products, leaving meter
usage unclear even though no diagnostic fires. Conversely, alună occurs
in recognizable comparisons despite a lemma warning. No automatic
acceptance, rejection or accuracy estimate follows from these checks.
