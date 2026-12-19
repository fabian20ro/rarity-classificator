"""Resumable native Score collection. Default mode is offline verification."""

from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
FROZEN = json.loads((HERE.parent / "2026-12-18-nemotron-strict/report.json").read_text())
MODEL = "nvidia-nemotron-3.5-decision-8b"
URL = "http://127.0.0.1:1234"


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def load_grid(folder):
    path = folder / "first.csv"
    if hashlib.sha256(path.read_bytes()).hexdigest() != FROZEN["sha256"]["first.csv"]:
        raise ValueError("Changed queue")
    with path.open() as stream:
        rows = sorted(csv.DictReader(stream), key=lambda r: -int(r["defined_tokens"]))
    for r in rows:
        a, b = [request(folder, r, k) for k in ("defined", "control")]
        if not a["state"]["evidence"]["senses"]:
            raise ValueError("No definition")
        a["state"]["evidence"]["senses"] = []
        if a != b:
            raise ValueError("Control mismatch")
    return rows


def request(folder, row, arm):
    q = json.loads((folder / arm / (row["word_id"] + ".json")).read_text())
    if (
        digest(q) != row[arm]
        or q["model"] != MODEL
        or q["state"]["word"] != row["word"]
        or digest(q["questions"]) != FROZEN["question_sha256"]
    ):
        raise ValueError("Changed request")
    return q


def validate(q, d, estimate):
    a = d["answers"]["ro_score"]
    p = a["probabilities"]
    if (
        d["model"] != MODEL
        or a["type"] != "score"
        or set(p) != set("01234")
        or a["legend"] != dict(zip("01234", q["questions"]["ro_score"]["criteria"]))
        or not all(type(v) in (float, int) and 0 <= v <= 1 for v in p.values())
        or abs(sum(p.values()) - 1) > 1e-6
        or d["usage"]["input_tokens"] != estimate + 106
    ):
        raise ValueError("Invalid response or unexpected token count")
    return next(i + 1 for i in range(5) if sum(p[str(k)] for k in range(i + 1)) >= 0.5)


def collect(session, q, *, token_limit=4096):
    if int(subprocess.check_output(["sysctl", "-n", "kern.memorystatus_vm_pressure_level"])) == 4:
        raise RuntimeError("Memory pressure")
    models = session.get(URL + "/api/v1/models", timeout=10, allow_redirects=False).json()["models"]
    instances = [i for m in models for i in m["loaded_instances"] if i["id"] == MODEL]
    if (
        len(instances) != 1
        or instances[0]["config"]["parallel"] != 1
        or any(
            instances[0]["config"][k] != token_limit
            for k in ("context_length", "physical_batch_size", "eval_batch_size")
        )
    ):
        raise RuntimeError("Unexpected model configuration")
    start = time.time()
    response = session.post(URL + "/v1/systemone", json=q, timeout=120, allow_redirects=False)
    response.raise_for_status()
    return dict(request=q, response=response.json(), start=start, end=time.time())


def replay(folder, work, rows, session=None):
    records = work / "responses"
    records.mkdir(exist_ok=True)
    results = []
    used = set()
    last = 0
    for i, r in enumerate(rows, 1):
        scores = {}
        for arm in ("defined", "control"):
            if arm == "control" and scores["defined"] != 3:
                break
            path = records / (r[arm] + ".json")
            q = request(folder, r, arm)
            fresh = not path.exists()
            if fresh:
                if session is None:
                    raise ValueError("Missing response")
                d = collect(session, q)
            else:
                d = json.loads(path.read_text())
            if d["request"] != q or not last <= d["start"] < d["end"] or path in used:
                raise ValueError("Request mismatch or overlap")
            scores[arm] = validate(q, d["response"], int(r[arm + "_tokens"]))
            if fresh:
                tmp = path.with_suffix(".tmp")
                tmp.write_text(json.dumps(d, ensure_ascii=False))
                tmp.replace(path)
            last = d["end"]
            used.add(path)
        results.append(
            dict(
                word_id=r["word_id"],
                word=r["word"],
                defined=scores["defined"],
                control=scores.get("control", ""),
                trigger=int(scores.get("control") == 4),
            )
        )
        if session and (i <= 10 or i % 100 == 0):
            print(i, len(used), flush=True)
    if set(records.glob("*.json")) != used:
        raise ValueError("Unexpected records")
    print(
        len(results),
        len(used),
        Counter(r["defined"] for r in results),
        Counter(r["control"] for r in results),
    )
    return results


def main(folder, work, mode):
    import fcntl

    work.mkdir(exist_ok=True)
    with (work / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        rows = load_grid(folder)
        if mode in ("pilot", "check-pilot"):
            rows = rows[:10]
        if mode in ("pilot", "run"):
            import requests

            with requests.Session() as session:
                session.trust_env = False
                replay(folder, work, rows, session)
        elif mode == "preflight":
            print(len(rows), rows[0]["word"], rows[0]["defined_tokens"])
        elif mode in ("check-pilot", "verify"):
            replay(folder, work, rows)
        else:
            raise ValueError(mode)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else "verify")
