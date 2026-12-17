# Offline inventory screen

Use the frozen inventory, excluding every human-rated form and all 1,000
previously screened forms. Group all inventory IDs by exact spelling.
A row in need-score.csv budgets **one native Romanian Score** request.
It does not authorize inference or a score change. No Choice, Noul,
retries, warm-up or evaluation calls are included.

## Reproduction

Run from the repository root. Set root to the private D1 archive directory,
dex to the local dex_definitions cache, spacy_python to the interpreter with
spaCy 3.7.5 and ro_core_news_sm 3.7.0. Use the project environment with
wordfreq 3.1.1 for the other steps. Each output must be new.

```sh
dir=docs/research/2026-12-17-inventory-screen
work=$(mktemp -d)
export PYTHONPATH=src
"$spacy_python" "$dir/extract.py" "$root/fineweb-2026-10-26/source/concordances.csv" "$work/pos.csv"
python "$dir/lexical.py" "$root" "$dex" "$work/lex.json"
python "$dir/replay.py" "$root" "$work" "$work/results"
diff -u "$dir/report.json" "$work/results/report.json"
```

Keep the local projections and both CSVs private. The report binds them
by SHA-256. Replay checks frozen inputs before and after the screen and
publishes the directory atomically. Changes to live caches or an additional
Score archive require reviewing the new evidence before updating hashes.

## Evidence contract

- Count retained FineWeb contexts, up to two, separately from raw document
  counts. Require distinct normalized document hashes. Only an aligned exact
  token with a consistent POS within the snippet counts. A fallback form
  needs the same compatible category in both documents.
- Use all exact LOC categories and any extra labels from usable local senses
  with verified parent chains. LOC noun genders collapse for POS matching.
  A DEX cache hit by Scrabble key alone is insufficient. Verify the original
  spelling including diacritics. Missing definitions leave LOC evidence in
  place, as in the 1,000-form experiment. This is a category check only.
- For positive wordfreq forms screen competing spellings in both the
  inventory and the Romanian best list. Require a clear POS conflict.
  Exclude supported feminine definite nouns under the existing two-document
  rule. Residual alerts require no D1 request under this policy.
- Scan native Score probability archives by spelling, including incompatible
  experiments. Stop on any new overlap pending protocol and input checks.
  Reusing results by spelling alone would conflate prompts.
- No accuracy estimate for these unlabelled forms. Keep baseline until a
  separate decision. A future run still needs frozen prompt inputs with
  lexical provenance, including the original LOC distinctions.

## Frozen results

Of 17,474 fallback forms, 8,055 lack the required POS pair. The other
9,419 represent 9,748 inventory IDs. The 10 probability files contain
1,150 distinct Score forms and zero overlap. All 9,419 would need a new
request. 1,287 have usable local definitions, 8,132 lack them.

For 10,671 observed forms, 10,000 lack an alternative. Of 671 remaining,
309 lack a clear POS conflict, 113 have definite noun support and 249
remain flagged. None of these 10,671 contributes to the Score budget.

Checks included all 63,873 word/document identities against concordances
(SHA-256 4bc58a2faa75d5be50fdd801676fcc22113a023e14162da241658216dfc34eb1),
all 1,000 historical document counts using their original lexical inputs,
an independent set comparison on all eligible spelling/POS/document triples
and a second byte-identical replay. The unknown LOC code T alongside V
on mânca does not affect the queue. Both contexts are infinitives and
there is no competing spelling.

The local dictionary is a partial cache. Across both branches, 1,309 cache
keys point to another spelling. With LOC alone the screen would budget
9,376 requests and retain 258 spelling alerts. Adding aligned sense labels
yields 43 more eligible forms and 9 fewer alerts.
