"""Count frozen native Score inputs offline with the Decision GGUF tokenizer."""

import csv
import hashlib
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
WORK = Path("build/loc6-frozen-v1")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def queue():
    pin = (HERE / "batches.sha256").read_text().split()[0]
    if (
        sha(WORK / "first.csv") != pin
        or sha(HERE / "template.json")
        != json.loads((HERE / "manifest.json").read_text())["template.json"]
    ):
        raise ValueError("Frozen inputs changed")
    template = json.loads((HERE / "template.json").read_text())
    bank = {}
    with (WORK / "first.csv").open() as f:
        for r in csv.DictReader(f):
            i, k = r["word_id"], r["arm"]
            q = dict(template, state=json.loads(r["state"]))
            key = hashlib.sha256(
                json.dumps([i, k, q], sort_keys=True, ensure_ascii=False).encode()
            ).hexdigest()
            if key != r["request"] or i in bank or k not in ("B", "C"):
                raise ValueError("Invalid request")
            bank[i] = {k: q}
    if len(bank) != 78096:
        raise ValueError("Incomplete campaign")
    return dict(sorted(bank.items(), key=lambda item: int(item[0])))


if __name__ == "__main__":
    bank = queue()
    count = runpy.run_path(str(HERE.parent / "2026-12-18-nemotron-strict/prepare.py"))["tokens"]
    (vocab,) = (Path.home() / ".lmstudio/models/netprojects").glob("*Decision*/*Decision*Q8_0.gguf")
    ns = count(
        Path("build/count").resolve(), vocab, [next(iter(v.values())) for v in bank.values()]
    )
    if max(ns) > 3584:
        raise ValueError("Context reserve exceeded")
    tmp = WORK / "tokens.tmp"
    with tmp.open("w") as f:
        wr = csv.writer(f, lineterminator="\n")
        wr.writerow(["word_id", "tokens"])
        wr.writerows(zip(bank, ns, strict=True))
    tmp.replace(WORK / "tokens.csv")
    print(len(ns), min(ns), max(ns), sum(ns), sha(WORK / "tokens.csv"))
