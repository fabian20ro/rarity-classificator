"""One locked, resumable campaign. Pilot is the first 20 IDs in the full queue."""

import csv
import json
import sys
import requests
from budget import HERE, WORK, queue, sha
from classificator.loc6_grammar import execute
from classificator.loc6_nemotron import native


def main(mode):
    if mode not in ("pilot", "check-pilot", "run", "verify"):
        raise ValueError("Invalid mode")
    bank = queue()
    path = WORK / "tokens.csv"
    if sha(path) != (HERE / "tokens.sha256").read_text().strip():
        raise ValueError("Budget changed")
    with path.open() as f:
        rows = list(csv.DictReader(f))
    if [r["word_id"] for r in rows] != list(bank):
        raise ValueError("Token order mismatch")
    ns = [int(r["tokens"]) for r in rows]
    if min(ns) < 1 or max(ns) > 3584:
        raise ValueError("Invalid token budget")
    work = WORK / "campaign"
    pilot = dict(list(bank.items())[:20])

    def replay(batch, session=None):
        def count(qs):
            if len(qs) != len(batch):
                raise ValueError("Unexpected job count")
            return ns[: len(qs)]

        collect = None if session is None else lambda q: native["collect"](session, q)
        return execute(work, batch, count, collect)

    if mode in ("check-pilot", "verify"):
        replay(pilot if mode == "check-pilot" else bank)
        return
    if mode == "run":
        # Validate a complete prefix offline before allowing more inference.
        n = sum(1 for _ in (work / "responses").glob("*.json"))
        if not 20 <= n <= len(bank):
            raise ValueError("Verified pilot required")
        replay(dict(list(bank.items())[:n]))
    with requests.Session() as s:
        s.trust_env = False
        batch = pilot if mode == "pilot" else bank
        replay(batch, s)
        replay(batch)
        print(json.dumps({"verified": len(batch)}), flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "verify")
