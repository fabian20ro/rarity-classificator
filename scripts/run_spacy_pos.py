#!/usr/bin/env python3
"""Run a pinned local POS baseline, or reproduce its report without spaCy inference."""

import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from classificator.evaluation.dataset import _sha256
from classificator.evaluation.d1_compatibility import _check_hashes
from classificator.evaluation.spacy_pos import SpacyTagger, collect_pos_csv, compare_pos_csv


def _offline_only(event, args):
    if event in {"socket.connect", "socket.getaddrinfo"}:
        raise RuntimeError("POS experiment is offline: network/DB/LLM connections prohibited")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contexts", type=Path, required=True)
    parser.add_argument("--d1-comparison", type=Path, required=True)
    parser.add_argument("--lexical", type=Path, required=True)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--report-dir", type=Path, required=True)
    parser.add_argument("--compare-only", action="store_true")
    args = parser.parse_args()
    sys.addaudithook(_offline_only)
    protected = {
        str(p.resolve()): _sha256(p) for p in [args.contexts, args.d1_comparison, args.lexical]
    }
    if not args.compare_only:
        os.environ["OMP_NUM_THREADS"] = "1"
        os.environ["OPENBLAS_NUM_THREADS"] = "1"
        import spacy
        import numpy

        if spacy.__version__ != "3.7.5" or numpy.__version__ != "1.26.4":
            raise ValueError("Require frozen spaCy3.7.5/numpy1.26.4 environment")
        spacy.require_cpu()
        spacy.util.fix_random_seed(0)
        pipeline = spacy.load("ro_core_news_sm")
        if pipeline.meta["version"] != "3.7.0" or pipeline.lang != "ro":
            raise ValueError("Require Romanian ro_core_news_sm3.7.0")
        model = dict(
            name="ro_core_news_sm",
            version="3.7.0",
            spacy=spacy.__version__,
            license=pipeline.meta["license"],
            cpu=True,
            sequential=True,
            pipeline=pipeline.pipe_names,
            python=sys.version,
            distributions={
                d.metadata["Name"]: d.version for d in importlib.metadata.distributions()
            },
            files={
                str(p.relative_to(pipeline.path)): _sha256(p)
                for p in sorted(pipeline.path.rglob("*"))
                if p.is_file()
            },
            source_revision="2349b649bd5a9dd167ee88983fa57130186d00a4",
        )
        collect_pos_csv(args.contexts, args.run_dir, tagger=SpacyTagger(pipeline), model=model)
    report = compare_pos_csv(
        args.contexts, args.run_dir, args.d1_comparison, args.lexical, args.report_dir
    )
    _check_hashes(protected)
    print(
        json.dumps(
            {c: v["pos"] for c, v in report["cohorts"].items()}, ensure_ascii=False, indent=2
        )
    )


if __name__ == "__main__":
    main()
