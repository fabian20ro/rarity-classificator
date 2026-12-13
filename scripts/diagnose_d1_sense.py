"""Verify an existing D1 sense run and diagnose saved distributions offline."""

import argparse
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from classificator.evaluation.dataset import _sha256, read_bound_manifest
from classificator.evaluation.semantic_campaign import _save, _check_hashes
from classificator.evaluation.d1_sense_diagnostic import diagnose_sense_csv

if __package__:
    from .compare_d1_sense import compare
else:
    from compare_d1_sense import compare


def diagnose(run_dir, output_dir):
    run, out = map(lambda p: Path(p).resolve(), (run_dir, output_dir))
    if out.exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent, prefix=".diagnose-sense-") as tmp:
        work = Path(tmp)
        compare(run, work / "verified")
        protocol = json.loads((run / "protocol.json").read_text())
        package = Path(protocol["package_dir"])
        manifest = read_bound_manifest(package / "manifest.json")
        baseline = [Path(p) for p in manifest["inputs"] if Path(p).name == "comparison.csv"]
        if len(baseline) != 1:
            raise ValueError("Require unique bound baseline")
        result = diagnose_sense_csv(
            package, run / "campaigns/all/sense", baseline[0], work / "result"
        )
        proof = json.loads((work / "verified/verification.json").read_text())
        _check_hashes({**result["inputs"], **proof["sources"]})
        result["runtime_verification_sources"] = proof["sources"]
        result["cli_sha256"] = _sha256(Path(__file__))
        shutil.copyfile(work / "verified/verification.json", work / "result/run-verification.json")
        _save(work / "result/report.json", result)
        (work / "result").rename(out)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = diagnose(args.run, args.output)
    print(
        json.dumps(
            {
                c: {
                    k: {
                        f: v[f]
                        for f in [
                            "retained_accepted",
                            "eligible_lost",
                            "rejected_removed",
                            "unresolved_removed",
                        ]
                    }
                    for k, v in group["arms"].items()
                }
                for c, group in result["cohorts"].items()
            },
            indent=2,
        )
    )
