#!/usr/bin/env python3
"""Build local occurrence evidence, then compare fixed abstention rules offline."""

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from classificator.evaluation.occurrence_evidence import (
    LangidDetector,
    build_occurrence_evidence,
    compare_occurrences_csv,
)


def offline_only(event, args):
    if event in {"socket.connect", "socket.getaddrinfo"}:
        raise RuntimeError("Offline occurrence experiment: network/DB/LLM prohibited")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contexts", type=Path, required=True)
    parser.add_argument("--lexical", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--compare-only", action="store_true")
    args = parser.parse_args()
    sys.addaudithook(offline_only)
    if not args.compare_only:
        os.environ["OMP_NUM_THREADS"] = "1"
        os.environ["OPENBLAS_NUM_THREADS"] = "1"
        import langid.langid as language
        import numpy

        if importlib.metadata.version("langid") != "1.1.6" or numpy.__version__ != "1.26.4":
            raise ValueError("Require pinned langid1.1.6/numpy1.26.4 environment")
        identifier = language.LanguageIdentifier.from_modelstring(language.model, norm_probs=False)
        model_blob = (
            language.model if isinstance(language.model, bytes) else language.model.encode()
        )
        model = dict(
            name="langid",
            version="1.1.6",
            numpy=numpy.__version__,
            python=sys.version,
            language_count=len(identifier.nb_classes),
            languages=list(identifier.nb_classes),
            model_sha256=hashlib.sha256(model_blob).hexdigest(),
            implementation_sha256=hashlib.sha256(Path(language.__file__).read_bytes()).hexdigest(),
            scoring="raw_log_scores_not_calibrated_confidence",
            sequential=True,
        )
        if model["language_count"] != 97:
            raise ValueError("Unexpected language inventory")
        build_occurrence_evidence(
            args.contexts,
            args.lexical,
            args.baseline,
            args.package,
            detector=LangidDetector(identifier),
            model=model,
        )
    report = compare_occurrences_csv(args.package, args.baseline, args.report)
    print(json.dumps({c: v for c, v in report["cohorts"].items()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
