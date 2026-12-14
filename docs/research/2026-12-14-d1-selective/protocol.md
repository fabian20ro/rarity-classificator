# Selective overrides, fixed before scoring

Use the December 14 distributions, then repeat unchanged on November 7
as a sensitivity check. Same labels, not two independent samples. Five
frozen grouped folds on 150, fit on all 150 for the risk-selected 50.
No threshold search. The cohorts were inspected in earlier experiments.

Compare baseline with four one-level steps. Clamp all changes to ±1.
- Disagreement control moves toward affine D1 if the gap is at least two.
- Distribution control also requires the native probability mass on the
  proposed side (1+2 for lower, 4+5 for higher) to exceed the opposite
  side by at least 0.10. This is directional support, not a probability
  that baseline is wrong.
- Lexical-only control moves toward 1 or 5 when the gap to that endpoint
  is at least two. Evidence for lower rarity requires two distinct literal
  heading definitions with explicit empty usage labels and no number
  restriction. Evidence for higher rarity requires full POS coverage
  and every recorded sense explicitly marked rare, old or regional.
  Otherwise abstain. Lexical diversity is a proxy, not proof of familiarity.
- Primary requires the distribution control and matching lexical direction.

Report paired severe errors and excess beyond ±1 on each cohort and
true 1/4/5. Require strict overall improvement on at least one cohort
and no regression in either metric on either cohort and protected levels.
Compare against both baseline and lexical-only. No automatic promotion.

The two aggregate reports are byte-identical. dec-report.json covers both runs.
