"""Private spaCy pass over the frozen FineWeb snippets."""

import csv
import sys
from pathlib import Path
import spacy
from classificator.evaluation.spacy_pos import _observation, SpacyTagger
from classificator.evaluation.dataset import _sha256


def extract(source, output):
    digest = _sha256(source)
    model = spacy.load("ro_core_news_sm")
    if (model.meta["version"], spacy.__version__) != ("3.7.0", "3.7.5"):
        raise ValueError("Unexpected spaCy version")
    tokens = SpacyTagger(lambda doc: doc)
    with source.open(newline="") as stream, output.open("x", newline="") as target:
        rows = list(csv.DictReader(stream))
        docs = model.pipe((r["context"] for r in rows), batch_size=128)
        for i, (row, doc) in enumerate(zip(rows, docs, strict=True)):
            data = _observation(dict(row, word_id=i + 1, context_id=i), tokens(doc))
            data.pop("word_id")
            data["document"] = row["sha256"]
            if not i:
                writer = csv.DictWriter(target, fieldnames=list(data))
                writer.writeheader()
            writer.writerow(data)
    if _sha256(source) != digest:
        raise ValueError("Changed concordances")
    print(digest, _sha256(output))


if __name__ == "__main__":
    extract(*map(Path, sys.argv[1:]))
