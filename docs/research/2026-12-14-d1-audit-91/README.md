# Offline audit of 91 unlabelled disagreements

Use the local archives from the [coverage study](../2026-12-14-d1-coverage/README.md)
and its private work directory containing contexts.csv and comparison.csv.
Additional inputs are the October 31 GPT campaign predictions and October 28
CoRoLa frequencies. replay.py checks the frozen hashes before and after the run.

```sh
dir=docs/research/2026-12-14-d1-audit-91
out=$(mktemp -d)
PYTHONPATH=src python "$dir/replay.py" "$archive_root" "$work" "$out/results"
diff -ru "$dir/results" "$out/results"
```

Only unlabelled baseline 4 with two compatible documents, documents-only 3
and unchanged distribution signal qualify. The 50 reviewed forms are excluded.
The first blocker is a calibrated level above 2. Independently, lower_support
checks P(1 or 2) minus P(4 or 5) ≥ 0.10 from archived survival probabilities.
GPT 1–2 denotes a discrepancy of at least two levels from baseline.
Counts of identical passages collapse whitespace. Different hostnames and
different snippets do not establish editorial independence.

Lexical flags inspect senses matching the observed spaCy category. Mark
number restrictions and regional, învechit, rar or livresc usage. Restricted
means all matching senses are marked, mixed means some, unmarked means none.
Missing matching senses or metadata yield unknown. No sense disambiguation.
No automatic score changes or inference of ground truth.

Noncommercial research using Vasile Păiș (2022),
[CoRoLa Frequency Lists v1](https://zenodo.org/records/7091535),
[CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/).
Report aggregate statistics only. Raw counts, FineWeb passages, URLs and
dictionary text stay local.
