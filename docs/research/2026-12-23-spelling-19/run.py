"""Research only. Compare exact-spelling wordfreq / CoRoLa ratios."""

import csv
import runpy
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

if not __debug__:
    raise RuntimeError("Assertions required")
root, out, private = map(Path, sys.argv[1:])


def replay(folder, filename):
    base = Path(__file__).resolve().parents[1] / folder
    args = sys.argv
    with TemporaryDirectory() as tmp:
        target = Path(tmp) / "audit"
        try:
            sys.argv = [str(base / filename), str(root), str(target)]
            state = runpy.run_path(sys.argv[0])
        finally:
            sys.argv = args
        for p in (base / "results").iterdir():
            assert p.read_bytes() == (target / p.name).read_bytes(), p
    return state


def save(path, rows):
    with path.open("x", newline="") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


global_audit = replay("2026-12-23-global-audit", "run.py")
spelling = replay("2026-12-22-spelling-fallback", "audit.py")
controls = global_audit["controls"]
data = global_audit["data"]
freq = spelling["freq"]
variants = spelling["variants"]
assert all(
    data[w]["current"] == int(controls[w]["truth"]) == 5
    for w in ("bromocet", "cașerare", "eolit")
)
assert "caserare" not in data
pool = {}
for w, r in data.items():
    if r["wordfreq"] and r["alt"] and r["co_ok"]:
        rivals = variants(w)
        pool[w] = dict(
            word=w,
            competitors="|".join(rivals),
            stronger=int(max(freq.get(v, 0) for v in rivals) > r["wordfreq"]),
            ratio=r["wordfreq"] / r["corola"],
            current=r["current"],
            web_ratio=r["fineweb"] / r["corola"] if r["fw_ok"] else "",
        )
summary = []
changes = []
for threshold in (5, 10, 20):
    for stronger in (0, 1):
        chosen = {
            w
            for w, r in pool.items()
            if r["ratio"] >= threshold and r["stronger"] >= stronger
        }
        auto = chosen - controls.keys()
        if threshold == 10 and not stronger:
            targets = [pool[w] for w in sorted(auto)]
            assert len(targets) == 19
        assert all(data[w]["current"] < 4 and data[w]["route"] != "held" for w in auto)
        for group in ("150", "50"):
            for mode in ("final_oof", "final_frozen"):
                for step in (1, 2):
                    stats = Counter()
                    for w, c in controls.items():
                        if c["cohort"] != group:
                            continue
                        y, p = int(c["truth"]), int(c[mode])
                        q = min(4, p + step) if w in chosen else p
                        a, b = abs(y - p), abs(y - q)
                        stats["before"] += a >= 2
                        stats["after"] += b >= 2
                        stats["fixed"] += a >= 2 > b
                        stats["added"] += a < 2 <= b
                        stats["exact_delta"] += (b == 0) - (a == 0)
                        stats["changed"] += p != q
                        if p != q:
                            changes.append(
                                dict(
                                    threshold=threshold,
                                    stronger=stronger,
                                    group=group,
                                    mode=mode,
                                    step=step,
                                    word=w,
                                    truth=y,
                                    old=p,
                                    new=q,
                                )
                            )
                    assert (
                        stats["after"]
                        == stats["before"] - stats["fixed"] + stats["added"]
                    )
                    summary.append(
                        dict(
                            threshold=threshold,
                            stronger=stronger,
                            group=group,
                            mode=mode,
                            step=step,
                            exposed=len(auto),
                            **stats,
                        )
                    )
out.mkdir(exist_ok=True)
private.mkdir(exist_ok=True)
save(private / "targets.csv", targets)
save(out / "summary.csv", summary)
save(out / "changes.csv", changes)
print(Counter((r["current"], r["stronger"]) for r in targets))
