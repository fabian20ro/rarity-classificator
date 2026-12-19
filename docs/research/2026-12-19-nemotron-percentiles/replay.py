"""Reproduce the paired raw and percentile comparisons using #130's verified inputs."""

from pathlib import Path
import runpy
import sys

BASE = Path(__file__).resolve().parents[1] / "2026-12-19-nemotron-risk"
if __name__ == "__main__":
    runpy.run_path(str(BASE / "risk.py"))["replay"](Path(sys.argv[1]), percentiles=True)
