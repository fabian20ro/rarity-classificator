"""Offline sensitivity of a one-level reduction on archived exact forms."""

import csv
import runpy
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

if not __debug__:
    raise RuntimeError("Assertions required")
root, out = map(Path, sys.argv[1:])
prior = Path(__file__).resolve().parents[1] / "2026-12-23-global-audit"


def replay():
    args = sys.argv
    with TemporaryDirectory() as tmp:
        try:
            sys.argv = [str(prior / "run.py"), str(root), tmp]
            state = runpy.run_path(sys.argv[0])
        finally:
            sys.argv = args
        for p in (prior / "results").glob("*.csv"):
            assert p.read_bytes() == (Path(tmp) / p.name).read_bytes(), p
    return state["data"], state["controls"]


def passes(row, source, ppm):
    fw = row["fw_ok"] and row["fineweb"] * 1_000_000 >= ppm
    co = row["co_ok"] and row["corola"] * 1_000_000 >= ppm
    return {"both": fw and co, "fineweb": fw, "corola": co}[source]


def save(name, rows):
    with (out / name).open("x", newline="") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


data, controls = replay()
auto = {w for w, r in data.items() if w not in controls and r["current"] == 4}
held = {w for w in auto if data[w]["route"] == "held"}
assert len(auto) == 60412 and len(held) == 55
metrics = []
exposure = []
changes = []
prior_hits = {}
for ppm in (0.5, 1, 2):
    hits = {}
    for source in ("fineweb", "corola", "both"):
        selected = {w for w in auto | controls.keys() if passes(data[w], source, ppm)}
        hits[source] = selected
        if source in prior_hits:
            assert selected <= prior_hits[source]
        prior_hits[source] = selected
        candidates = auto & selected
        if ppm == 1 and source == "both":
            assert len(candidates) == 618 and len(candidates & held) == 3
        exposure.append(
            dict(
                ppm=ppm,
                source=source,
                raw=len(candidates),
                held=len(candidates & held),
                exposed=len(candidates - held),
            )
        )
        for method in ("final_oof", "final_frozen"):
            for cohort in ("150", "50"):
                before = after = fixed = added = exact0 = exact1 = changed = 0
                for w, r in controls.items():
                    if r["cohort"] != cohort:
                        continue
                    p = int(r[method])
                    q = 3 if p == 4 and w in selected else p
                    y = int(r["truth"])
                    old = abs(y - p) >= 2
                    new = abs(y - q) >= 2
                    before += old
                    after += new
                    fixed += old and not new
                    added += new and not old
                    exact0 += p == y
                    exact1 += q == y
                    if p != q:
                        changed += 1
                        changes.append(
                            dict(
                                ppm=ppm,
                                source=source,
                                method=method,
                                cohort=cohort,
                                word=w,
                                truth=y,
                                old=p,
                                new=q,
                                severe_before=int(old),
                                severe_after=int(new),
                            )
                        )
                assert after == before - fixed + added
                assert before == (
                    7 if cohort == "50" else 9 if method == "final_oof" else 8
                )
                metrics.append(
                    dict(
                        ppm=ppm,
                        source=source,
                        method=method,
                        cohort=cohort,
                        changed=changed,
                        before=before,
                        after=after,
                        fixed=fixed,
                        added=added,
                        exact_before=exact0,
                        exact_after=exact1,
                    )
                )
    assert hits["both"] == hits["fineweb"] & hits["corola"]
out.mkdir(exist_ok=True)
save("metrics.csv", metrics)
save("exposure.csv", exposure)
save("changes.csv", changes)
