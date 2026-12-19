# Nemotron vs D1 on the frozen 156

## Protocol before collection

Reuse #134's exact context IDs. Match every request against the frozen
November D1 campaign record, including candidate order and Romanian
Choice question. Replace only model. No reference labels, prior choices
or rarity scores in requests. Run serially. Compare binary acceptance
of any S candidate against archived eligibility on the 156 contexts
and nested 120 without common hosts. Count false accepts, missed eligible
contexts, paired improvements and regressions, and the original 90% gate.
Repeat #134's ranking budgets of 5, 10 and 15 on each model's accepted
queue with the same frozen training reference. No refit or new labels.

## Reproduction

Public replay needs the project environment and checked-in files only.
The comparison regenerates #134 and checks all three D1 CSVs byte for
byte before calculating the paired changes. Grouping by hostname uses
the original #133 flags. The two samples overlap. Count abstention and
none_supported as non-acceptance, regardless of the precise candidate ID.
In paired.csv, improved means only Nemotron agrees with eligibility,
worse means only D1 does. Budgets apply to each model's own accepted
queue and measure false acceptances captured. The reference does not
identify a correct sense index. Results do not validate rarity scores.

```sh
export PYTHONPATH=src
dir=docs/research/2026-12-19-nemotron-transfer-156
tmp=$(mktemp -d)
python "$dir/compare.py" "$tmp/results"
diff -ru "$dir/results" "$tmp/results"
```

Private replay uses the original November campaign under build/d1 and
saved LM Studio receipts. Use a fresh predictions path. Only an explicit
trailing collect argument on the second command permits inference.
Keep all prompts and receipts private.

```sh
original="$archive/occurrence-sense-2026-11-09"
work="$archive/nemotron-transfer-156-2026-12-19"
python "$dir/run.py" "$original" | diff - "$dir/requests.sha256"
mkdir "$tmp/check"
ln -s "$work/responses" "$tmp/check/responses"
python "$dir/run.py" "$original" "$tmp/check"
diff -u "$dir/predictions.csv" "$tmp/check/predictions.csv"
```

Use LM Studio native nvidia-nemotron-3.5-decision-8b, parallel 1, context,
physical and evaluation batches 8192. The first 20 responses were saved
at 4096. Request 21 returned HTTP 400 at 4096. It used 6384 input tokens
when retried unchanged at 8192. The original 20 were retained on resume.
The shared runner still defaults to 4096 for the December 18 experiments.

## Results

[Predictions](predictions.csv) · [Paired changes](results/paired.csv) ·
[Coverage](results/coverage.csv) · [Rankings](results/budgets.csv) ·
[D1 control](../2026-12-19-d1-risk-transfer/results/budgets.csv)

156 successful sequential responses in 692 s elapsed including the
configuration change. One rejected attempt before retry. Maximum input
6,880 tokens. All original request bodies matched after replacing only
the model, and private replay reproduced the text-free CSV exactly.

| Contexts | Model | Agreement | Eligible accepted | Rejected accepted |
|---|---|---:|---:|---:|
| 156 | D1 | 103/156 | 87/126 | 14/30 |
| 156 | Nemotron | 134/156 | 121/126 | 17/30 |
| 120 | D1 | 75/120 | 60/94 | 11/26 |
| 120 | Nemotron | 103/120 | 91/94 | 14/26 |

Always accepting scores 126/156 and 94/120. Relative to D1, Nemotron
fixes 40 errors and introduces nine overall, and fixes 35 and introduces
seven on new hosts. The net benefit comes from fewer missed eligible
contexts. On the full set the single-candidate subgroup improves by
two false accepts avoided, while multiple candidates add five net false
accepts. Under a 90% positive-vote gate Nemotron retains 62 eligible
and seven rejected contexts overall, 45 eligible and six rejected on
new hosts. D1 retains none. This is a per-occurrence diagnostic.

False accepts captured at 5 / 10 / 15 slots in each model's own queue:

| Sample | Model | Unclear | 1 − winner | Conditional raw | Conditional percentile |
|---|---|---:|---:|---:|---:|
| 156 | D1 | 1/2/4 | 2/3/4 | 0/1/2 | 0/2/4 |
| 156 | Nemotron | 1/4/7 | 0/1/2 | 0/0/2 | 0/1/2 |
| 120 | D1 | 1/2/4 | 2/4/5 | 1/1/2 | 2/4/4 |
| 120 | Nemotron | 1/4/6 | 0/0/1 | 1/1/2 | 0/1/3 |
