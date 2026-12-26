"""Private LOC6 native Score experiment. No promotion or database access."""

import json
import runpy
import unicodedata
from pathlib import Path
from tempfile import TemporaryDirectory

from .evaluation.d1_publication import _rename_exclusive
from .evaluation.dataset import _sha256
from .loc6 import FIELDS, digest, read, write

RESEARCH = Path(__file__).resolve().parents[2] / "docs/research"
SERIAL = RESEARCH / "2026-12-20-nemotron-serial/run.py"
runner = runpy.run_path(str(SERIAL))
native = runner["native"]
POS = {
    ("N", "F"): "substantiv feminin",
    ("N", "M"): "substantiv masculin",
    ("N", "N"): "substantiv neutru",
    ("A", ""): "adjectiv",
    ("V", ""): "verb",
}
QUESTION = dict(
    type="score",
    instructions=(
        "Estimează familiaritatea formei românești exacte din word pentru un adult românofon obișnuit. "
        "Păstrează grafia, majusculele, diacriticele și flexiunea. Nu completa diacritice lipsă. "
        "Folosește cel mai familiar sens compatibil cu partea de vorbire și genul din valid_pos. "
        "Nu prelua familiaritatea altui omonim. Lipsa unei definiții nu indică raritate. "
        "Nivelul mai mic indică familiaritate mai mare."
    ),
    criteria=[
        "Vocabular cotidian de bază, cunoscut și folosit de aproape toți adulții românofoni.",
        "Vocabular comun, înțeles ușor de majoritatea adulților românofoni.",
        "Vocabular cu familiaritate moderată, care nu este universal în uzul cotidian.",
        "Vocabular rar: specializat, regional sau literar.",
        "Vocabular foarte obscur sau puternic arhaic.",
    ],
)


def request(row):
    pos = POS[row["type"], row["gender"]]
    return dict(
        model=native["MODEL"],
        questions=dict(ro_score=QUESTION),
        state=dict(
            word=row["word"], inventory_type=row["type"], evidence=dict(valid_pos=[pos])
        ),
    )


def fingerprints(root):
    paths = [
        root / "inventory.csv",
        root / "pending.csv",
        root / "scored/scores.csv",
        Path(__file__),
        SERIAL,
        Path(native["__file__"]),
    ]
    return {
        (
            str(path.relative_to(root))
            if path.is_relative_to(root)
            else str(path.relative_to(RESEARCH.parents[1]))
        ): _sha256(path)
        for path in paths
    }


def prepare(root, out, *, count):
    before = fingerprints(root)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp) / "queue"
        details = build(root, stage, count)
        if before != fingerprints(root):
            raise ValueError("Inputs changed")
        report = dict(
            **details,
            inputs=before,
            upload_allowed=False,
            sha256={p.name: _sha256(p) for p in stage.iterdir()},
        )
        (stage / "manifest.json").write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n"
        )
        _rename_exclusive(stage, out)
        return _sha256(out / "manifest.json")


def build(root, out, count):
    inventory = read(root / "inventory.csv")
    rows = [r for r in inventory if r["status"] == "pending"]
    if (
        not rows
        or len({int(r["word_id"]) for r in inventory}) != len(inventory)
        or len({r["epoch"] for r in inventory}) != 1
        or any(r["added"] != "True" or int(r["revision"]) <= 0 for r in rows)
    ):
        raise ValueError("Invalid LOC6 pending inventory")

    def identities(items):
        return [tuple(r[k] for k in FIELDS[:3]) for r in items]

    for name in ("pending.csv", "scored/scores.csv"):
        if identities(rows) != identities(read(root / name)):
            raise ValueError("Changed pending membership or order")
    queries = [request(r) for r in rows]
    counts = count(queries)
    if any(type(n) != int or not 0 < n <= 4096 - 512 for n in counts):
        raise ValueError("Token budget exceeded")
    out.mkdir()
    ledger = [
        dict(r, request=digest(q), tokens=n)
        for r, q, n in zip(rows, queries, counts, strict=True)
    ]
    write(out / "ledger.csv", FIELDS[:4] + ["request", "tokens"], ledger)
    (out / "requests.jsonl").write_text(
        "".join(
            json.dumps(q, sort_keys=True, ensure_ascii=False) + "\n" for q in queries
        )
    )

    return dict(
        **panel(inventory, read(root / "scored/scores.csv"), out),
        ids=len(rows),
        forms=len({r["word"] for r in rows}),
        model=native["MODEL"],
        max_tokens=max(counts),
        prompt=digest(QUESTION),
    )


def family(row):
    return "".join(
        c
        for c in unicodedata.normalize("NFD", row["word"].casefold())
        if not unicodedata.combining(c)
    )


def panel(inventory, baseline, out):
    if any(
        r["route"] not in {"frequency_thresholds", "missing_group_median"}
        for r in baseline
    ):
        raise ValueError("Invalid baseline route")
    old = {family(r) for r in inventory if r["status"] != "pending"}
    missing = {family(r) for r in baseline if r["route"] == "missing_group_median"}
    groups = {"missing": {}, "observed": {}}
    overlap = 0
    for row in inventory:
        if row["status"] != "pending":
            continue
        key = family(row)
        if key in old:
            overlap += 1
            continue
        groups["missing" if key in missing else "observed"].setdefault(key, []).append(
            row
        )
    sample = []
    stats = {}
    for route, size in [("missing", 200), ("observed", 50)]:
        group = groups[route]
        selected = sorted(group, key=lambda k: digest(["loc6-blind-v1", k]))[:size]
        chosen = [row for key in selected for row in group[key]]
        stats[route] = dict(families=len(group), sample=len(selected), ids=len(chosen))
        sample.extend(chosen)
    sample.sort(key=lambda r: digest(["order", r["word_id"]]))
    write(out / "blind.csv", FIELDS[:4], sample)
    return dict(panel=stats, overlap_ids=overlap)


def verify(root, out, fingerprint):
    manifest = out / "manifest.json"
    if _sha256(manifest) != fingerprint:
        raise ValueError("Wrong manifest")
    report = json.loads(manifest.read_text())
    if report["inputs"] != fingerprints(root):
        raise ValueError("Changed snapshot or implementation")
    for name, value in report["sha256"].items():
        if _sha256(out / name) != value:
            raise ValueError(f"Changed {name}")
    rows = read(out / "ledger.csv")
    jobs = []
    with (out / "requests.jsonl").open() as stream:
        for r, line in zip(rows, stream, strict=True):
            q = json.loads(line)
            if digest(q) != r["request"] or q != request(r):
                raise ValueError("Changed request")
            key = digest([fingerprint, r["word_id"], r["request"]])
            jobs.append((dict(r, word_ids=r["word_id"], request=key), q))
    if len(jobs) != report["ids"]:
        raise ValueError("Incomplete queue")
    return jobs


def execute(root, out, fingerprint, collect=None):
    jobs = verify(root, out, fingerprint)
    work = out / "run"

    keys = {id(q): r["request"] for r, q in jobs}

    def sealed(q):
        record = collect(q)
        return dict(record, checksum=digest([keys[id(q)], record]))

    for path in (work / "responses").glob("*.json"):
        checked_receipt(path)
    runner["execute"](jobs, work, sealed if collect is not None else None)
    rows = []
    for r, q in jobs:
        path = work / "responses" / (r["request"] + ".json")
        receipt = checked_receipt(path)
        response = receipt["response"]
        level = native["validate"](q, response, int(r["tokens"]))
        probs = response["answers"]["ro_score"]["probabilities"]
        rows.append(
            dict(
                word_id=r["word_id"],
                word=r["word"],
                level=level,
                **{f"p{i+1}": probs[str(i)] for i in range(5)},
            )
        )
    tmp = work / "predictions.tmp"
    write(tmp, list(rows[0]), rows)
    tmp.replace(work / "predictions.csv")


def checked_receipt(path):
    record = json.loads(path.read_text())
    if record.pop("checksum", None) != digest([path.stem, record]):
        raise ValueError(f"Invalid receipt: {path.name}")
    return record


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "check", "verify", "collect"))
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--counter", type=Path)
    parser.add_argument("--gguf", type=Path)
    parser.add_argument("--manifest-sha256")
    args = parser.parse_args()
    root, out = args.root, args.out
    if args.mode == "prepare":
        if not args.counter or not args.gguf:
            parser.error("Need --counter and --gguf for offline tokenization")
        from .loc6 import validate

        audit = validate(root)
        if not audit["remaining"]:
            parser.error("No pending entries")
        tokenizer = runpy.run_path(
            str(RESEARCH / "2026-12-18-nemotron-strict/prepare.py")
        )["tokens"]
        print(
            prepare(
                root,
                out,
                count=lambda qs: tokenizer(args.counter.resolve(), args.gguf, qs),
            )
        )
        return
    if not args.manifest_sha256:
        parser.error("Need the previously saved --manifest-sha256")
    params = (root, out, args.manifest_sha256)
    if args.mode == "check":
        print(len(verify(*params)))
    elif args.mode == "verify":
        execute(*params)
    else:
        import requests

        with requests.Session() as session:
            session.trust_env = False
            execute(*params, lambda q: native["collect"](session, q))


if __name__ == "__main__":
    main()
