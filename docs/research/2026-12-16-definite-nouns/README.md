# Definite nouns in spelling alerts

Freeze the spelling + POS screen on 106 reviewed and 144 unlabelled forms.
Count the five shared controls once. Split off a possible definite noun
only when both contexts conflict with allowed POS, all matched occurrences
are definite singular feminine nouns with one common lemma, and the exact
lemma exists as a noun in the local inventory. Limit this diagnostic to
the regular final ă → a pattern with every other letter unchanged.

Keep conflicting or unsupported noun evidence unresolved. Leave unresolved
forms flagged when measuring the effect of removing supported cases from
the spelling queue. Remaining flags do not prove omitted diacritics.
No rating, model estimate or audit verdict enters the morphology rule.

## Replay

From the repository root with the project environment active

```sh
dir=docs/research/2026-12-16-definite-nouns
tmp=$(mktemp -d)
PYTHONPATH=src python "$dir/replay.py" "$tmp/results"
diff -ru "$dir/results" "$tmp/results"
```

Optional extraction from the frozen FineWeb inventory and the private
spaCy work directory of the [coverage replay](../2026-12-14-d1-coverage/README.md)

```sh
PYTHONPATH=src python "$dir/replay.py" "$archive_root/fineweb-2026-10-26/source/vocabulary.csv" "$work/comparison.csv" "$tmp/inputs"
diff -ru "$dir/inputs" "$tmp/inputs"
```

The compact evidence keeps one row per context. A nonempty lemma list
requires every exact occurrence to satisfy the morphological checks and
the context to have incompatible POS. The vocabulary projection keeps all
matching noun entries, including multiple IDs for one spelling. Lookup
uses exact normalized spelling. No reconstruction from a Scrabble key.

In results/flags.csv, flag is the original spelling + POS alert. Remaining
alerts exclude supported noun readings. Unresolved means at least one
candidate passage but insufficient agreement or lexical evidence.
No_candidate means neither passage supplied a qualifying candidate.
Delta is baseline minus reference and stays blank for unlabelled rows.
The group names 150 and 50 identify the original cohorts, with only 101
and 5 positive-frequency members. The 144 unlabelled rows have no error
metrics. This is a retrospective screen, with no change to scoring.
