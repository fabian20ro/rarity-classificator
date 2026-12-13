#!/usr/bin/env python3
"""Verify an offline D1 archive against local CSV inputs without writing files."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from classificator.evaluation.d1_archive import verify_archive


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("inputs", type=Path, help="Local features.csv and inputs.json directory")
    parser.add_argument("references", type=Path, help="Local human references CSV")
    parser.add_argument("--comparison", type=Path, help="Class-bias archive for ordinal results")
    args = parser.parse_args(argv)
    try:
        result = verify_archive(args.archive, args.inputs, args.references, args.comparison)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"Verification failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
