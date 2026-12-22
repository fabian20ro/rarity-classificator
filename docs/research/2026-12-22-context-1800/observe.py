"""Local language and morphology at the same occurrence. No ratings."""

import csv
import re
import sys
from pathlib import Path

from classificator.evaluation.dataset import _write_csv
from classificator.evaluation.occurrence_evidence import _enough_text, _quality, _window

folder = Path(sys.argv[1])
with (folder / "docs.csv").open(newline="") as stream:
    rows = list(csv.DictReader(stream))
mode = sys.argv[2]
assert mode in ("pos", "language")
if mode == "pos":
    import spacy

    nlp = spacy.load("ro_core_news_sm", exclude=["ner", "parser"])
    parsed = nlp.pipe((r["context"] for r in rows))
else:
    from langid import classify

    parsed = [None] * len(rows)
data = []
for r, doc in zip(rows, parsed, strict=True):
    w, text = r["word"], r["context"]
    if doc is None:
        whole = classify(text)[0]
    else:
        tokens = {t.idx: t for t in doc if t.text == w}
    for match in re.finditer(r"(?<!\w)" + re.escape(w) + r"(?!\w)", text):
        a, b = match.span()
        item = dict(word=w, document=r["document"], offset=a)
        if doc is None:
            l, h = _window(text, a, b)
            local = text[l:h]
            item.update(
                whole=whole,
                local=classify(local)[0] if _enough_text(local) else "?",
                quality="|".join(_quality(text, a, b, local)),
            )
        else:
            t = tokens.get(a)
            item.update(
                pos=t.pos_ if t else "",
                lemma=t.lemma_ if t else "",
                morph=str(t.morph) if t else "",
            )
        data.append(item)
_write_csv(folder / (mode + ".csv"), list(data[0]), data)
print(mode, len(data))
