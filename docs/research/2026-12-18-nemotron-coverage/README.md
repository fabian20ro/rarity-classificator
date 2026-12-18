# Inventory demand for the native Nemotron 4 → 3 rule

A coverage audit only. No classification, database connection, score change
or authorization to run a campaign. Use the private archive and the project
environment with wordfreq 3.1.1. Run from the repository root.

```sh
dir=docs/research/2026-12-18-nemotron-coverage
work=$(mktemp -d)
export PYTHONPATH=src
python "$dir/extract.py" "$archive" "$rebus" "$work/index"
python "$dir/replay.py" "$archive" "$work/index" "$work/results"
diff -u "$dir/report.json" "$work/results/report.json"
```

Set archive to build/d1 and rebus to the local generator-rebus checkout.
Use fresh outputs. Index generation scans the prior audit's verified cache
and two review archives. Keep source text, per-form CSVs and raw responses
local. Replay can reuse the frozen index. A new archive needs a new review.

## Reading the private ledger

- inventory.csv groups all IDs by exact spelling. Blank predictions and
  triggers are unknown. Only a POS-only 4 followed by a defined 3 with
  the [signal](../2026-12-18-nemotron-signals/README.md) triggers the rule.
  Protect human forms regardless of either prediction.
- Signal categories are mutually exclusive in order of precedence. Absence
  from Romanian wordfreq first, then positive frequency below one per million
  (no observations), then a competitor in the inventory, then a competitor
  only in wordfreq. Keep both raw counts even for absent targets.
- Archive verification reconstructs the original 200 requests, the 478
  additional definition / spelling records and 14 recoveries. Compare the
  projected distributions with their frozen digests. The extra spelling
  instructions and LiquidAI D1 scores cannot fill a native pair.
- missing.csv includes unprotected forms with a signal and at least one
  locally supported exact sense. Require LOC POS and explicit noun gender
  overlap. Partial POS coverage stays visible. An empty sense list cannot
  serve as a second independent request. A missing definition blocks the
  pair even if a POS-only call would be possible.
- queue=eligible restricts the broad ledger to the earlier two-document
  screen and requires the observed POS. queue=blocked can still have other
  senses for the broad audit. Do not treat the broad file as a production
  queue. Freeze complete prompts, restrictions and context lengths first.
- Each estimate assumes one native Score per distinct form per arm.
  No retries, warm-ups, or separate calls for senses, IDs or POS.

## Results and demand

[Report](report.json) covers 77,698 IDs and 75,147 forms. The 200 protected
forms account for all archived predictions. 47 have only a POS control.
Of 153 historic pairs, 80 have a signal and 17 exhibit 4 → 3. No archived
pair supports an automatic change outside the reviewed sample.

| Automatic scope | Forms |
|---|---:|
| Neither native prediction | 74,947 |
| No applicable signal | 10,125 |
| Signal, needs additional senses | 54,877 |
| Signal and local lexical support, missing both arms | 9,945 |

Of the 9,945, 9,548 lack frequency, 252 have an inventory competitor and
145 have a wordfreq-only competitor. 32 have partial POS coverage.
Of 9,419 in the earlier queue, 1,811 have some usable POS. Only 1,770
match the observed POS, with two partially covered for other POS.
For historical compatibility the earlier queue is a separate subset.
Do not add its demand to the broad total.

| Scope | Defined first | Conditional scenario | Complete pairs |
|---|---:|---:|---:|
| All locally supported signal forms | 9,945 | 12,680 | 19,890 |
| Two-document subset | 1,770 | 2,257 | 3,540 |

For rule detection only, request the defined prediction first, then the
POS-only control only for a native 3. Total calls are N plus the unknown
count of defined 3s. The scenario uses 22/80 observed 3s among historic
signal pairs, versus 60/80 POS-only 4s in reverse order. These samples
were selected differently from the queue. This is a planning illustration,
not a forecast or an accuracy estimate. If all 64,822 unprotected signal
forms acquired lexical evidence, full pairing would cost 129,644 calls.
