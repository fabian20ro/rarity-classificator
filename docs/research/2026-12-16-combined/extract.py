"""Extract NER and punctuation flags offline without exporting passages."""

import csv
from pathlib import Path
import sys
import spacy

from classificator.evaluation.combined_screen import context_signals
from classificator.evaluation.dataset import _sha256, _read_csv

HERE = Path(__file__).resolve().parent
WITNESSES = HERE.parent / "2026-12-16-definite-nouns/inputs/contexts.csv"


def extract(pilot, additional, output):
    for path, digest in [
        (pilot, "d56ea71ab8b125f879e9e4341c8146c12eca43acec09ffd16dd7f21882d4d72f"),
        (additional, "1171d5386d8f4c5e8f6f191daaf9d005fd576a29300f749576584bb39bdbfbe8"),
        (WITNESSES, "5fea6e0ce65aa48002dcce06888001a61d2fb67e74fd900e48a87999495155e7"),
    ]:
        if _sha256(path) != digest:
            raise ValueError("Changed context archive")
    spacy.require_cpu()
    spacy.util.fix_random_seed(0)
    model = spacy.load("ro_core_news_sm")
    if (model.meta["version"], spacy.__version__) != ("3.7.0", "3.7.5"):
        raise ValueError("Changed NER model")
    fields = ["context_id", "word_id", "word", "document_sha256", "context"]
    sources = {
        r["context_id"]: r for path in (additional, pilot) for r in _read_csv(path, set(fields))
    }
    rows = []
    for r in _read_csv(WITNESSES, set(fields[:3])):
        source = sources[r["context_id"]]
        text = source["context"]
        if any(source[k] != r[k] for k in fields[:3]) or any(t.isupper() for t in text):
            raise ValueError("Unexpected identity or casing")
        doc = model(text)
        spans = [(e.start_char, e.end_char, e.label_) for e in doc.ents]
        name, period, expansion = context_signals(r["word"], text, spans)
        rows.append(
            dict(
                **{k: source[k] for k in fields[:4]},
                name=int(name),
                period=int(period),
                expansion=int(expansion),
            )
        )
    with output.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    extract(*map(Path, sys.argv[1:]))
