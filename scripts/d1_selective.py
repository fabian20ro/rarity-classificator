"""Offline diagnostic on frozen Score probabilities. See the selective experiment protocol."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from classificator.evaluation.d1_selective import evaluate_selective, extract_signals
from classificator.evaluation.dataset import _vocabulary, _write_csv
from classificator.models import BaseWordRow


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("references", type=Path)
    parser.add_argument("signals", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--extract-from",
        type=Path,
        help="Local v2 inputs root with 150/50 vocabulary.csv and corrected.csv",
    )
    args = parser.parse_args()
    if args.extract_from:
        rows = []
        for cohort in ("150", "50"):
            root = args.extract_from / cohort
            items = [
                BaseWordRow(int(r["word_id"]), r["word"], r["type"])
                for r in _vocabulary(root / "vocabulary.csv")
            ]
            rows.extend(extract_signals(root / "corrected.csv", items))
        if args.signals.exists() or args.signals.is_symlink():
            raise FileExistsError(args.signals)
        _write_csv(args.signals, list(rows[0]), rows)
    report = evaluate_selective(args.inputs, args.references, args.signals, args.output)
    for cohort, methods in report["cohorts"].items():
        print(
            cohort,
            {m: (v["all"]["severe"], v["all"]["excess_error_total"]) for m, v in methods.items()},
        )
        print(report["changes"][cohort])
        print({m: v["all"] for m, v in report["paired"][cohort].items()})
    print({m: v["passes"] for m, v in report["decisions"].items()})


if __name__ == "__main__":
    main()
