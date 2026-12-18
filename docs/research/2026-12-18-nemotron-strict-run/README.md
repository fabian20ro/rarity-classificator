# Native strict queue run

Use the [frozen inputs](../2026-12-18-nemotron-strict/README.md).
The private folder is build/d1/nemotron-strict-2026-12-18. Set work to
that directory. Replay from the repository root in the project environment.

```sh
dir=docs/research/2026-12-18-nemotron-strict-run
export PYTHONPATH=src
python "$dir/run.py" "$work/final" "$work/campaign" verify
tmp=$(mktemp -d)
python "$dir/report.py" "$work/final" "$work/campaign" "$tmp/results"
diff -u "$dir/report.json" "$tmp/results/report.json"
```

Only explicit pilot and run modes use localhost. Pilot covers the ten
longest defined payloads. Check-pilot (lowercase check-pilot) verifies
that subset before continuing with run. The same campaign directory
retains every validated request by digest across restarts. A directory
lock and blocking calls enforce serial operation within the campaign.
Use one local instance, context and both batch sizes 4,096, parallel 1.
No automatic retries. Check input token count against the measured JSON
plus 106. Stop for unexpected model, configuration, changed input,
overlap, invalid response or critical memory pressure.

The pilot returned eight 2s and two 4s. All ten were reused. Total elapsed
time 3,853 seconds, including pilot verification. Lower median Score of 3
with definitions requested a control without senses. Only that control
can establish a 4 → 3 transition. Empty controls in predictions.csv mean
unrequested. triggers.csv is a subset for offline analysis only.

| Observed POS | Forms | Controls | 4 → 3 |
|---|---:|---:|---:|
| Noun | 1,170 | 336 | 244 |
| Verb | 312 | 76 | 53 |
| Adjective | 286 | 97 | 65 |
| Total | 1,768 | 509 | 362 |

The [report](report.json) freezes private CSV hashes and aggregates.
None of these forms has a human rating. Do not infer accuracy or
unconditional control distributions from this selected sample. Historical
coverage reports describe the archives before this run. Reuse these new
records for identical requests in future demand estimates. No upload.
