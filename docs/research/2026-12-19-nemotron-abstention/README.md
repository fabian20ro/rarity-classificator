# Nemotron refusals and uncertainty

[Occurrence ledger](results/contexts.csv) · [Groups](results/groups.csv)

Only the original 100 audited contexts have a reference. Exclude all 81
additional snippets from #128. The #123 replay verifies both hashes,
the grid, choice labels and distributions before analysis.

```sh
dir=docs/research/2026-12-19-nemotron-abstention
tmp=$(mktemp -d)
PYTHONPATH=src python "$dir/audit.py" "$tmp/results"
diff -ru "$dir/results" "$tmp/results"
```

## Decision and reference

Any positive S choice counts as acceptance. A supported occurrence has
a representative sense in the audit. Of 57 accepted supported contexts,
47 match the representative ID. The other ten remain binary hits.
The 32 without an established match include two inconclusive reviews.
Audit kind unclear and model choice unclear are separate. A refusal is
none_supported. A strong acceptance has winning probability ≥ 0.90.

| Lexical candidates | False accepts / unsupported | False refusals / supported | Strong false accepts |
|---|---:|---:|---:|
| One | 6/15 | 4/27 | 2 |
| Multiple | 9/17 | 7/41 | 2 |
| Total | 15/32 | 11/68 | 4 |

Of 27 refusals, 11 missed supported uses. The only unclear choice was
on noise. False accepts by audit type were noise 8/11, sense gap 5/11,
spelling 1/3, inconclusive 1/2, name 0/3 and mention 0/2. With one
candidate, noise accounts for 4/5 false accepts among noisy contexts
and gaps for 1/5 among gaps. With multiple candidates both are 4/6.
The four strong errors are colora and flirta (noise), cerși and fașă
(gaps). No causal conclusion about candidate count follows.

## Probability diagnostic

Medians on supported vs unsupported contexts are 1.61% vs 43.24%
for none_supported and 0.42% vs 7.28% for unclear. AUC measures the
fraction of unsupported/supported pairs ranked with the unsupported
example higher, counting ties as half. Blank if only one class is
present. Groups overlap. The accepted subset excludes both non-votes.

| Subset | n | AUC none_supported | AUC unclear | AUC sum |
|---|---:|---:|---:|---:|
| All | 100 | .8065 | .8506 | .8203 |
| Accepted | 72 | .8363 | .8830 | .8515 |
| Accepted, single | 29 | .7029 | .8841 | .7899 |
| Accepted, multiple | 43 | .9118 | .8595 | .8922 |

These are exploratory rankings on selected paired contexts, not calibrated
error probabilities. As a diagnostic, abstaining on an accepted choice
when the two non-votes sum to at least 0.50 removes only contor slot 2,
loses no supported acceptance and cannot affect a ≥0.90 winner. No
operational threshold changed. Validate any ranking rule by holding out
whole forms, keeping the original pair decision as a separate outcome.
