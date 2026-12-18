# FineWeb2 re-extraction for 50 frozen forms

## Scope and reproducibility

Same frozen revision, shard sizes, seed and quota prefixes as the October
sample. No new sampling. Examine at most 100,000 rows with the existing
1 GiB transfer ledger and 5 GiB free-space floor. The ledger includes a
40 MiB reserve, a per-request allowance and any pending reservations.
Collect only the 50 spellings from the original 4 → 1 simulation.
Set the per-form limit to 164, the largest previously observed document
count in [the frozen table](../2026-12-18-fineweb-missed/counts.csv).
The standard collector default remains two. Use a fresh campaign directory.
Implementation and limit are part of the resume binding.

Only the collection command requires network access. Set archive to the
private build/d1 directory and spacy_python to the local spaCy 3.7.5
environment with ro_core_news_sm 3.7.0. Keep work outside source control.

```sh
export PYTHONPATH=src
dir=docs/research/2026-12-18-fineweb-50
work="$archive/fineweb-50-2026-12-18"
mkdir -p "$work"
python "$dir/collect.py" "$archive" "$work"
"$spacy_python" docs/research/2026-12-17-inventory-screen/extract.py \
  "$work/source/concordances.csv" "$work/pos.csv"
python "$dir/audit.py" "$archive" "$work" "$work/results"
diff -ru "$dir/results" "$work/results"
```

The audit checks the sampling CSV hash, per-form document and hostname
counts, both original document identities and the first two complete
concordance rows against the archived export. Only 2020–2024 snippets
enter the analysis. Keep the text, URLs, token observations, document
identifiers and request history private.

## Interpretation

One snippet per normalized document hash and form. Match exact tokens
after NFC, Romanian cedilla normalization and case folding. Preserve
diacritics. Require all target spans to align to spaCy with a consistent
category. Compare with the frozen POS of the original pair using the
same noun, adjective and verb mapping as the simulation. The other_pos
column includes unsupported or unclear categories. Hostnames are counted
per form. New hosts exclude both original hostnames. A distinct hostname
does not guarantee independent authorship, and POS agreement does not
establish meaning.

In forms.csv the needed column is populated only for the 11 missed
positives. In report.json the all group requires at least one additional
witness per form. The missed group uses the one or two new matches
required by #126. These are availability bounds.

The additional diversity check excludes snippets identical to either
original context and requires distinct new hostnames and distinct text
among the qualifying snippets. The quota is one for controls and one
or two for missed positives. For two, the available hostname/text pairs
must contain at least two different hosts and two different texts. This
suffices to select two disjoint pairs, even if a text occurs on more
than one host. Near-duplicates can remain.

## Observed results

[Per form](results/forms.csv) · [Hashes and totals](results/report.json)

100,000 rows examined. 385,836,138 payload bytes received and 436,626,538
charged. All 100 original snippets reproduced, plus 1,005 extra pairs
across 979 document hashes. Of the extra pairs, 904 match POS, 90 have
other or unsupported predictions and 11 fail alignment or consistency.
44/50 have an extra matching POS. 42/50 also have fresh text on a new
hostname. Capacity caps each form at two such witnesses. There are 39
forms with two and three with one, or 81 possible snippets.

Of the 11 missed forms, 10 meet their quota after POS and nine also
meet the stronger source and text condition. For gheată the two new
hosts yield adjective predictions, while the noun comes from a known
host. For opina one new document is predicted as a noun and the other
as a verb on a known host. These automatic tags may be wrong. No claim
about semantic recovery follows from these counts.
