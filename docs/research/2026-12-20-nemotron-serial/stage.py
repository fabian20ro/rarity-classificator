from pathlib import Path
import runpy
import sys

BASE = Path(__file__).resolve().parent.parent / "2026-12-20-nemotron-coherence"

if __name__ == "__main__":
    runpy.run_path(str(BASE / "prepare.py"))["prepare"](*map(Path, sys.argv[1:]), resolve_loc=True)
