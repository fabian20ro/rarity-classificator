#!/usr/bin/env python3
"""Build a local score-free evidence pack; no network, subprocess or DB access."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path, help="targets.csv/json, lexical.csv, reviews.csv")
    parser.add_argument("wordfreq", type=Path, help="Existing CSV with adjacent metadata JSON")
    parser.add_argument("fineweb", type=Path, help="Existing manifest-bound FineWeb directory")
    parser.add_argument("corola", type=Path, help="Existing manifest-bound CoRoLa directory")
    parser.add_argument("output", type=Path, help="New local directory; never overwritten")
    parser.add_argument(
        "--document-confirmation",
        nargs=2,
        type=Path,
        metavar=("SAVED_PAIRS", "POS_CSV"),
        help="Attach optional second-document and sense identifiers to the CSV export",
    )
    args = parser.parse_args()

    def deny(*_args, **_kwargs):
        raise RuntimeError("Evidence export is offline: network, subprocess and DB forbidden")

    def guard(event, _args):
        if event in {"socket.connect", "socket.getaddrinfo", "subprocess.Popen", "os.system"}:
            deny()

    sys.addaudithook(guard)
    import psycopg

    psycopg.connect = deny
    from classificator.evaluation.usage_evidence import build_usage_evidence

    report = build_usage_evidence(
        args.inputs,
        args.wordfreq,
        args.fineweb,
        args.corola,
        args.output,
        document_confirmation=args.document_confirmation,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print("Local artifacts:", args.output.resolve())


if __name__ == "__main__":
    main()
