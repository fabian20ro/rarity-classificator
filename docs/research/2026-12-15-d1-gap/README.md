# Fixed 4→3 gap comparison

December primary, November sensitivity on the same labels. Use frozen
out-of-fold predictions on 150 and the full150 fit on 50 selected cases.
No fitting or threshold search. Only baseline 4 may move to 3. Keep the
two-document requirement (same exact form and compatible POS) and the
directional margin P(1 or 2) − P(4 or 5) ≥ 0.10. Compare calibrated D1
≤2 (strict) with ≤3 (relaxed). No human level enters the rule.

Require strict improvement in severe errors or excess beyond ±1 against
the strict rule, with no regression in either metric overall or at true
1, 4 and 5 in either cohort. Also compare baseline. No automatic promotion.

## Replay

From the repository root with the project environment active

```sh
dir=docs/research/2026-12-15-d1-gap
tmp=$(mktemp -d)
PYTHONPATH=src python "$dir/replay.py" "$tmp/results"
diff -ru "$dir/results" "$tmp/results"
```

The stored margin uses high minus low mass, so the comparison uses ≤ −0.10.
Both frozen snapshots reproduce the previous strict decisions. The JSON
reports match byte for byte. CSV margins vary between snapshots.
The selected 50 and pilot were examined earlier. This is exploratory evidence.

## Residual severe errors

Reproduce the breakdown below for either snapshot, using the same dir as above.

```sh
python - "$dir/results/dec.csv" <<'PY'
from collections import Counter
import csv
import sys

counts = Counter()
with open(sys.argv[1]) as stream:
    for r in csv.DictReader(stream):
        if abs(int(r["relaxed"]) - int(r["human_level"])) < 2:
            continue
        if r["baseline"] != "4":
            reason = "outside 4→3"
        else:
            reason = tuple(k for k, fail in [
                ("documents", int(r["documents"]) < 2),
                ("margin", float(r["margin"]) > -0.10),
                ("D1", int(r["d1_calibrated"]) > 3),
            ] if fail)
        counts[r["cohort"], reason] += 1
print(counts)
PY
```
