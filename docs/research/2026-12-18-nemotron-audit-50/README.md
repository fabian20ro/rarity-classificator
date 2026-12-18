# Documentary audit of the 50 largest drops

All 50 forms with fallback 4 and defined native 1 from the
[simulation](../2026-12-18-nemotron-simulation/README.md). This is a
single qualitative reading of the two frozen snippets per form against
the actual prompt senses. The selection, predictions and flags were known.
No independent human validation, new rarity labels or model requests.

[Decisions and rationales](review.csv) · [Counts and groups](report.json)

## Method

The two columns refer to doc1 and doc2 in the frozen large.csv.
Numbers are one-based **sense positions**, never rarity levels. A number
identifies a plausible representative sense with the observed POS. Where
definitions overlap, one representative suffices. A comparison can support
a sense if the referent is identifiable. An idiom or figurative extension
absent from the supplied definitions is recorded as a gap. The boundaries
are interpretive, especially for broad glosses such as ajusta and impur.

| Disposition | Snippets | Interpretation |
|---|---:|---|
| match | 68 | Coherent use compatible with an indexed sense |
| gap | 11 | Plausible use outside the supplied sense descriptions |
| noise | 11 | Incoherent or repetitive text, insufficient evidence |
| name | 3 | Proper name rather than the target lexical use |
| spelling | 3 | Context suggests a different spelling, including a probable typo |
| mention | 2 | Title or cited formula, held apart from ordinary use |
| unclear | 2 | Insufficient context to decide |

The replay resolves positions through links.csv, checks request hashes,
and stores the two document hashes, local sense IDs, text and reasons
privately. Same means both link to a shared sense ID. Different means
both have plausible matches but the selected IDs differ. It does not
prove that the senses are mutually exclusive. Two document hashes cannot
guarantee independent authorship. None of these outcomes measures rarity.

| Prior automatic flags | Forms | Same | Different | One match | No match |
|---|---:|---:|---:|---:|---:|
| Present | 9 | 4 | 0 | 3 | 2 |
| Absent | 41 | 17 | 4 | 15 | 5 |
| Total | 50 | 21 | 4 | 18 | 7 |

The seven without a clear match are not interchangeable. The two
sarma snippets point to sârmă. Both taler snippets concern scales and
both sădi snippets are figurative. Their dictionary coverage needs
review. For măslină one document contains a surname. For contor and
flirta both snippets are noisy. For cariocă the cosmetic and sporting
contexts do not establish the supplied writing-instrument sense.

## Replay

Set archive to the private build/d1 directory and run from the project root.

```sh
dir=docs/research/2026-12-18-nemotron-audit-50
tmp=$(mktemp -d)
PYTHONPATH=src python "$dir/audit.py" "$archive" "$tmp/results"
diff -u "$dir/report.json" "$tmp/results/report.json"
```

Replay verifies the saved annotations and regenerates aggregates. It
does not generate new semantic judgments. Keep audit.csv local.
