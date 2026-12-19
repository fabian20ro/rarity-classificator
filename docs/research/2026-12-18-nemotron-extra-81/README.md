# Nemotron on 81 additional FineWeb snippets

## Frozen protocol

First eligible pair in sample order with different new hosts and different
new texts, or the first eligible singleton. Keep all 50 forms. Use the same
positive candidate IDs and Choice prompt as #123. No audit labels, scores
or examples in requests. Freeze the ordered request hash before inference.

Compare two original documents with up to four documents. Confirm if any
candidate receives two votes from distinct documents, each at least 0.90.
Ignore unclear and none_supported. Report conflicting quorums separately.
Secondary diagnostic requires a pair spanning old and new documents for
new confirmations. Keep original confirmations in both comparisons.

Join #122 only after collection. A recovery or new error measures agreement
with the original two-document relation. New snippets have no independent
semantic labels. A previously negative pair may have valid new uses.
Also count agreement with the representative candidate on positive forms.

## Replay

From the repository root with project dependencies installed, public
comparison uses only the saved projections. Use fresh output paths.

```sh
export PYTHONPATH=src
dir=docs/research/2026-12-18-nemotron-extra-81
tmp=$(mktemp -d)
python "$dir/compare.py" compare "$dir/predictions.csv" "$tmp/results"
diff -ru "$dir/results" "$tmp/results"
```

For private verification set archive to build/d1. The first command
prints the ordered digest. The second verifies all request bodies,
chronology, model identity and probability vectors against saved records.
Only an explicit trailing collect argument on run.py permits inference.
Use the same Nemotron model with parallel 1, context and both batch sizes
4096. Keep private responses, snippets and document IDs outside Git.

```sh
work="$archive/nemotron-extra-81-2026-12-18"
python "$dir/run.py" "$archive" | diff - "$dir/requests.sha256"
python "$dir/run.py" "$archive" "$work"
python "$dir/compare.py" project "$work/predictions.csv" "$tmp/projected.csv"
diff -u "$dir/predictions.csv" "$tmp/projected.csv"
```

Slots 3 and 4 follow selection order. Selection uses the #127 POS check,
the original two hostnames and texts, and the lexicographically first
eligible pair of sample indices. New witnesses share neither host nor
text with one another or the original snippets. Use the first aligned
occurrence in each context and retain the original sense order.

## Results

[Per form](results/forms.csv) · [Summary](results/report.json) ·
[Text-free choices](predictions.csv)

81 sequential responses in 107 seconds from nvidia-nemotron-3.5-decision-8b.
Timestamp intervals did not overlap. Raw replay reproduced the CSV exactly.
68 positive choices, 11 none_supported and two unclear. The 42 forms
with new evidence include nine missed positives. Eight forms had no
eligible additions and remain in the denominator.

| Rule | Agreement among confirmations | Recall | Recovered | Added disagreements |
|---|---:|---:|---:|---:|
| Original | 10/11 | 10/21 | — | — |
| Any two | 10/19 | 10/21 | 0 | 8 |
| Require an original vote | 10/18 | 10/21 | 0 | 7 |

Nine confirmations match the representative ID under each rule.
No competing quorums. All eight additions are S1. The original audit
has different senses for locatar and pomadă, one supported document
for cerși, petardă, pneu, reciti and simpatiza, and none for flirta.
Only reciti depends exclusively on two new votes. Colora remains the
original disagreement. These are form-level disagreements with the
original relation, not evidence that the new snippets contain errors.

Post hoc diagnosis: no positive choice reaches 0.90 in the 18 additional
snippets for nine missed positives. Grepfrut, gulaș, suav and vișin each
repeat one ID across all four documents. Cerși, flirta, petardă, pneu
and simpatiza also show unanimity despite a negative original relation.
Do not promote this rule or treat repeated choices as independent proof.

Six of the eight additions have only one lexical candidate. Locatar and
pomadă have two. S1 frequency alone cannot establish an order effect.
