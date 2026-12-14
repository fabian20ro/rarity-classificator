"""Noncommercial offline diagnostic on archived inputs. Publish no raw corpus records."""

import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from collections import defaultdict

from classificator.evaluation.d1_divergences import audit, divergences, lexical_flags
from classificator.evaluation.d1_documents import document_counts
from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.dataset import _sha256, _write_csv
from classificator.evaluation.judge_comparison import _indexed

PRIOR = Path(__file__).resolve().parent.parent / "2026-12-14-d1-coverage"
SOURCE = PRIOR / "results/coverage.csv"


def read(path):
    with path.open(newline="") as stream:
        yield from csv.DictReader(stream)


def extract(root, work):
    selected = divergences(SOURCE)
    features = _indexed(PRIOR / "features.csv", {"word", "q2", "q3"})
    targets = {r["word"]: k for k, r in selected.items()}
    if len(targets) != 91 or len(selected) != 91:
        raise ValueError("Frozen population mismatch")
    docs = document_counts(work / "contexts.csv", work / "comparison.csv")
    pos = {r["word_id"]: r["observed_pos"] for r in read(work / "comparison.csv")}
    gpt = _indexed(
        root / "1000-judges-2026-10-31/gpt/campaign/predictions.csv",
        {"word", "status", "rarity_level"},
    )
    lexical = lexical_flags(
        root / "evidence-repair-2026-10-31/new-corrected/evidence.csv",
        {k: (r["word"], pos[k]) for k, r in selected.items()},
    )
    signals = _indexed(root / "corola-2026-10-28/source/frequencies.csv", {"word", "count"})
    witnesses = defaultdict(list)
    for r in read(root / "fineweb-2026-10-26/source/concordances.csv"):
        if r["word"] in targets:
            witnesses[targets[r["word"]]].append(r)
    rows = []
    for word, wid in targets.items():
        pair = witnesses[wid]
        hosts = {urlsplit(r["url"]).hostname for r in pair}
        snippets = {" ".join(r["context"].split()) for r in pair}
        if (
            any(data[wid]["word"] != word for data in (gpt, signals, features))
            or gpt[wid]["status"] != "scored"
            or docs[wid] != (word, 2)
            or len(pair) != 2
            or len({r["sha256"] for r in pair}) != 2
            or None in hosts
            or "" in snippets
        ):
            raise ValueError(f"Unverified evidence for {wid}")
        rows.append(
            dict(
                word_id=wid,
                word=word,
                observed_pos=pos[wid],
                q2=features[wid]["q2"],
                q3=features[wid]["q3"],
                gpt=gpt[wid]["rarity_level"],
                lexical=lexical[wid],
                distinct_passages=len(snippets),
                distinct_hosts=len(hosts),
                corola_count=signals[wid]["count"],
            )
        )
    return rows


def replay(root, work, output):
    prior = json.loads((PRIOR / "sources.json").read_text())
    hashes = {
        root / k: v for k, v in prior.items() if k.endswith(("concordances.csv", "evidence.csv"))
    }
    hashes.update(
        {
            PRIOR
            / "features.csv": "8af92d159f7595e59cfe2bcadf4062591d065fe5eea1b5c5eb2bd833bcc1e08c",
            SOURCE: "206ef80f81c088605d7aa58e87065d8e2ba7b8b8a1a9dcfd383e21f2cba1c48f",
            root
            / "1000-judges-2026-10-31/gpt/campaign/predictions.csv": "d3313bc7833f4335a000771dc80d30e8e5f2014ea0d71ccf4919d51205f0217d",
            root
            / "corola-2026-10-28/source/frequencies.csv": "bbdb5797043ea169f70cc890c8d9fb064ee9612cc3982541333a990d0ca80e3d",
            work
            / "contexts.csv": "1171d5386d8f4c5e8f6f191daaf9d005fd576a29300f749576584bb39bdbfbe8",
            work
            / "comparison.csv": "47ef16d0a71f8344016bd58cab263b09cf659ee9b1f1a6f179b4d92e0efa85aa",
        }
    )

    def check():
        for path, digest in hashes.items():
            if _sha256(path) != digest:
                raise ValueError(f"Changed input {path.name}")

    check()
    with TemporaryDirectory(dir=output.parent) as tmp:
        evidence = Path(tmp) / "inputs.csv"
        inputs = extract(root, work)
        _write_csv(evidence, list(inputs[0]), inputs)
        rows, report = audit(SOURCE, evidence)
        stage = Path(tmp) / "results"
        stage.mkdir()
        with (stage / "audit.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        (stage / "report.json").write_text(json.dumps(report, indent=2) + "\n")
        check()
        _rename_exclusive(stage, output)


if __name__ == "__main__":
    replay(*map(Path, sys.argv[1:]))
