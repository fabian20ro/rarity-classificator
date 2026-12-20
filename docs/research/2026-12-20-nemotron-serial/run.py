"""One blocking native Score call per missing inventory request."""

import csv
import fcntl
import sys
import json
import os
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
native = runpy.run_path(str(HERE.parent / "2026-12-18-nemotron-strict-run/run.py"))
digest = native["digest"]


def execute(jobs, work, collect=None):
    work.mkdir(exist_ok=True)
    with (work / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        _replay(jobs, work, collect)


def _replay(jobs, work, collect):
    records = work / "responses"
    records.mkdir(exist_ok=True)
    remaining = {p.stem for p in records.glob("*.json")}
    tmp = work / "scores.tmp"
    last = 0
    with tmp.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["word", "word_ids", "request", "level", "start", "end"])
        try:
            for i, (r, q) in enumerate(jobs, 1):
                path = records / (r["request"] + ".json")
                fresh = not path.exists()
                remaining.discard(r["request"])
                if fresh and remaining:
                    raise ValueError("Invalid checkpoint prefix")
                if fresh:
                    if collect is None:
                        raise ValueError("Missing record")
                    d = collect(q)
                else:
                    d = json.loads(path.read_text())
                if d["request"] != q or not last <= d["start"] < d["end"]:
                    raise ValueError("Changed request or overlap")
                level = native["validate"](q, d["response"], int(r["tokens"]))
                if fresh:
                    partial = path.with_suffix(".tmp")
                    with partial.open("w") as out:
                        json.dump(d, out, ensure_ascii=False)
                        out.flush()
                        os.fsync(out.fileno())
                    partial.replace(path)
                last = d["end"]
                writer.writerow([r["word"], r["word_ids"], r["request"], level, d["start"], last])
                if i <= 10 or i % 100 == 0:
                    stream.flush()
                    print(i, r["word"], level, flush=True)
        except KeyboardInterrupt:
            stream.close()
            tmp.replace(work / "scores.csv")
            raise
    if remaining:
        raise ValueError("Unexpected records")
    tmp.replace(work / "scores.csv")


def jobs(folder, report, *, pilot):
    from classificator.evaluation.dataset import _sha256

    for name, value in report["sha256"].items():
        if _sha256(folder / name) != value:
            raise ValueError(f"Changed {name}")
    with (folder / "ledger.csv").open(newline="") as stream:
        rows = [r for r in csv.DictReader(stream) if r["status"] == "pending"]
    rows.sort(key=lambda r: -int(r["tokens"]))
    if pilot:
        rows = rows[:10]
    with (folder / "requests.jsonl").open("rb") as stream:
        offsets = []
        while True:
            pos = stream.tell()
            if not stream.readline():
                break
            offsets.append(pos)
        for r in rows:
            stream.seek(offsets[int(r["line"]) - 1])
            q = json.loads(stream.readline())
            if digest(q) != r["request"] or q["state"]["word"] != r["word"]:
                raise ValueError("Changed payload")
            yield r, q


def main(folder, work, mode):
    if mode not in ("pilot", "check-pilot", "run", "verify"):
        raise ValueError("Invalid mode")
    manifest = json.loads((HERE / "report.json").read_text())
    rows = jobs(folder, manifest, pilot=mode in ("pilot", "check-pilot"))
    if mode in ("pilot", "run"):
        import requests

        with requests.Session() as session:
            session.trust_env = False
            execute(rows, work, lambda q: native["collect"](session, q))
    else:
        execute(rows, work)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3] if len(sys.argv) == 4 else "verify")
