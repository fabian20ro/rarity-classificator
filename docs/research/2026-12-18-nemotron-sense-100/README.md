# Nemotron Choice on 100 saved contexts

[Per occurrence](results/contexts.csv) · [Per pair](results/pairs.csv) ·
[Aggregate](results/report.json) · [Reference](../2026-12-18-nemotron-audit-50/README.md)

From the repository root in the project environment, replay without a
server or private files. The predictions contain no source text.

```sh
dir=docs/research/2026-12-18-nemotron-sense-100
tmp=$(mktemp -d)
PYTHONPATH=src python "$dir/compare.py" "$dir/predictions.csv" "$tmp/results"
diff -ru "$dir/results" "$tmp/results"
```

## Collection

The 50 forms are the complete 4 → 1 subset of the strict simulation.
Use the two document hashes per word from large.csv, the original
FineWeb snippets, saved spaCy analysis and all indexed senses in the
original Romanian Score request, preserving order. The first aligned
occurrence is the target when repeated (one gulaș snippet). No audit
conclusions, scores, risk flags or examples are sent. The existing
Romanian Choice question permits a candidate, none_supported or unclear.
The grid digest was frozen before collection. Ties abstain.

Native nvidia-nemotron-3.5-decision-8b, LM Studio, 4,096 context and
batch sizes, parallel 1. 100 serial responses in 140 seconds. Private
replay checks hashes, response identity, valid distributions and times.
Only the explicit collect mode can issue requests. The comparison step
joins the frozen audit after inference. Slots follow the audit document
order. Use fresh output filenames for the projection.

```sh
export PYTHONPATH=src
work="$archive/nemotron-sense-100-2026-12-18"
python "$dir/run.py" "$archive" "$work"
python "$dir/compare.py" "$work" "$archive/nemotron-strict-2026-12-18/audit50/audit.csv" "$tmp/public.csv"
cmp "$tmp/public.csv" "$dir/predictions.csv"
```

## Interpretation

| Audit | Candidate | No candidate or unclear |
|---|---:|---:|
| Supported | 57 | 11 |
| Unsupported | 15 | 17 |

Binary agreement 74/100 versus 68/100 for accepting every snippet.
Precision 57/72 (79.2%), recall 57/68 (83.8%), specificity 17/32 (53.1%).
Of 68 supported instances, 47 match the representative position exactly,
10 select a different candidate, and 11 select none. Always choosing S1
matches 52 positions, but falsely accepts all 32 unsupported cases.
This is a post hoc order baseline. Near-duplicate glosses such as the two
tree definitions for vișin make exact position agreement conservative.
There is one unclear response and 27 explicit rejections.

Both sarma and both taler occurrences were rejected. So were all three
names and both mentions. Noise caused eight false accepts out of 11,
including both flirta snippets. Five of 11 sense gaps were accepted.
These categories come from a single contextual review, not independent
rarity labels. Rejection versus abstention has no separate gold label.

For same-sense detection, 14 of 23 predicted shared matches also have
shared support in the audit (60.9% precision, 14/21 recall). Nine false
confirmations comprise seven with only one supported snippet, one with
different senses and one with no support. Only 12 of these 14 also agree
on the exact representative ID in both documents. Counts describe a
selected set. Do not infer inventory accuracy or promote any scores.
