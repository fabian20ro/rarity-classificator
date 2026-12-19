"""Blinded native Choice requests. No access to audit annotations."""

import csv
import fcntl
import json
from pathlib import Path
import runpy
import sys
import requests

from classificator.evaluation.dataset import _lexeme, _sha256, _write_csv
from classificator.evaluation.d1_choice import decode_compatibility
from classificator.evaluation.d1_sense import QUESTION

HERE = Path(__file__).resolve().parent
DOC = HERE.parent
native = runpy.run_path(str(DOC / "2026-12-18-nemotron-strict-run/run.py"))
digest = native["digest"]


def read(path):
    with path.open(newline="") as stream:
        yield from csv.DictReader(stream)


def payload(word, text, hit, senses):
    a, b = hit["start"], hit["end"]
    if not 0 <= a < b <= len(text) or _lexeme(text[a:b]) != word or not senses:
        raise ValueError("Invalid span or senses")
    candidates = [dict(id=f"S{i}", **s) for i, s in enumerate(senses, 1)]
    criteria = {c["id"]: f"Candidatul {c['id']}." for c in candidates}
    criteria.update(QUESTION["criteria"])
    state = dict(
        word=word,
        context=text,
        occurrence=dict(text=text[a:b], start=a, end=b, before=text[:a], after=text[b:]),
        observed_analysis={k: hit[k] for k in ("pos", "morph")},
        candidates=candidates,
    )
    return dict(
        model=native["MODEL"],
        state=state,
        questions=dict(compatibility=dict(QUESTION, criteria=criteria)),
    )


def grid(root):
    strict = root / "nemotron-strict-2026-12-18"
    large = strict / "simulation/large.csv"
    pos = root / "screen-28145-2026-12-17/pos.csv"
    snippets = root / "fineweb-2026-10-26/source/concordances.csv"
    for path, sha in [
        (
            large,
            json.loads((DOC / "2026-12-18-nemotron-simulation/report.json").read_text())[
                "large.csv"
            ],
        ),
        (
            pos,
            json.loads((DOC / "2026-12-17-inventory-screen/sources.json").read_text())["pos.csv"],
        ),
        (snippets, "4bc58a2faa75d5be50fdd801676fcc22113a023e14162da241658216dfc34eb1"),
    ]:
        if _sha256(path) != sha:
            raise ValueError("Changed source")
    targets = {
        (r["word"], r[k]) for r in read(large) if r["defined"] == "1" for k in ["doc1", "doc2"]
    }
    folder = strict / "final"
    inputs = {r["word"]: r for r in native["load_grid"](folder)}
    queries = {}
    for o, c in zip(read(pos), read(snippets), strict=True):
        key = (c["word"], c["sha256"])
        if key not in targets:
            continue
        if key != (o["word"], o["document"]) or key in queries:
            raise ValueError("Changed document")
        word = c["word"]
        source = native["request"](folder, inputs[word], "defined")
        hit = min(json.loads(o["occurrences_json"]), key=lambda h: h["start"])
        queries[key] = payload(word, c["context"], hit, source["state"]["evidence"]["senses"])
    if (
        queries.keys() != targets
        or len(queries) != 100
        or len({digest(q) for q in queries.values()}) != 100
    ):
        raise ValueError("Bad grid")
    return queries


def process(root, work, online=False):
    queries = grid(root)
    return process_queries(queries, work, HERE / "requests.sha256", online)


def process_queries(queries, work, frozen, online=False, *, token_limit=4096):
    if digest(list(queries.values())) != frozen.read_text().strip():
        raise ValueError("Unexpected requests")
    records = work / "responses"
    records.mkdir(exist_ok=True)
    rows = []
    last = 0
    with (work / "lock").open("a") as lock, requests.Session() as session:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        session.trust_env = False
        for (word, doc), q in queries.items():
            path = records / (digest(q) + ".json")
            if not path.exists() and online:
                raw = native["collect"](session, q, token_limit=token_limit)
                temp = path.with_suffix(".tmp")
                temp.write_text(json.dumps(raw, ensure_ascii=False))
                temp.replace(path)
            record = json.loads(path.read_text())
            response = record["response"]
            if (
                record["request"] != q
                or response["model"] != q["model"]
                or not last <= record["start"] < record["end"]
            ):
                raise ValueError("Wrong provenance or overlapping calls")
            last = record["end"]
            choice, p = decode_compatibility(
                json.dumps(response), labels=q["questions"]["compatibility"]["criteria"]
            )
            rows.append(
                dict(
                    word=word,
                    document=doc,
                    request=digest(q),
                    choice=choice,
                    probabilities=json.dumps(p, sort_keys=True),
                )
            )
            if online and len(rows) % 20 == 0:
                print(len(rows), flush=True)
        if len(list(records.glob("*.json"))) != len(queries):
            raise ValueError("Unexpected records")
        return rows


if __name__ == "__main__":
    rows = process(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:] == ["collect"])
    _write_csv(Path(sys.argv[2]) / "predictions.csv", list(rows[0]), rows)
