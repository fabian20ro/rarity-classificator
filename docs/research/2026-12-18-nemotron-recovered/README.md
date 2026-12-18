# Nemotron on recovered senses

Offline replay from repository root in the project environment

```sh
dir=docs/research/2026-12-18-nemotron-recovered
PYTHONPATH=src python "$dir/compare.py" | diff -u "$dir/report.json" -
```

The [index](../2026-12-18-lexical-index/README.md) supplied all 14 supported
forms from 61 missing definitions. No selection by error. The original
[Score run](../2026-12-18-nemotron/README.md) supplied the controls.
Only the list of senses changed. All 100 entries retained their parent
context and restrictions. Missing POS for mormăit (noun) and tifos
(adjective) are flagged outside the prompts. No human labels or prior
predictions in requests. Native lower median throughout.

Private reproduction requires the build/d1 archive one directory above
the checkout. Run prepare.py with a fresh output directory to reproduce
paired/pairs.csv and both request folders. Only enriched requests went
to local /v1/systemone, longest first, parallel=1. Keep raw records
under records/ next to paired/. In a fresh checkout without the output
CSV, project.py takes that parent directory and checks request hashes,
the exact control, model, legend, probabilities and nonoverlapping
intervals. Only compare.py joins human scores.

One rejected request before inference (masă, 4,566 input tokens, physical
batch default 512). Then 14 valid sequential responses from
nvidia-nemotron-3.5-decision-8b via llama.cpp. Context, evaluation batch
and physical batch were 8,192 versus 4,096 for archived controls.
No truncation or new control calls. Runtime differences and the selected
sample limit causal interpretation.

| Subset | Severe before → after | Exact before → after | MAE before → after |
|---|---|---|---|
| 5 from pilot150 | 0 → 0 | 4 → 3 | 0.200 → 0.400 |
| 9 from selected50 | 1 → 1 | 4 → 7 | 0.667 → 0.333 |
| Total | 1 → 1 | 8 → 10 | 0.500 → 0.357 |

Both severe transitions occur in the 12 forms with full POS coverage.
The two partial forms improve from one to two exact predictions. Only
one human L4 and one L5. No basis for generalizing to rare inventory.
