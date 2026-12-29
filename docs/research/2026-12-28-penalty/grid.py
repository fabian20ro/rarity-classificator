"""Paired subsampling, same training draws for all policies."""

from pathlib import Path
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.optimize import linprog
from scipy import sparse
import csv, json, hashlib
from classificator.loc6 import digest

if not __debug__:
    raise RuntimeError("Assertions required")
here = Path(__file__).parent
sample = here.parent / "2026-12-28-sample"


def read(path, pin=None):
    if pin:
        assert hashlib.sha256(path.read_bytes()).hexdigest() == pin
    with path.open() as f:
        return list(csv.DictReader(f))


def save(name, rows):
    with (here / name).open("w") as f:
        wr = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)


base = read(
    sample / "sample.csv", "d591e660e5eeff07306582c3317a8de21b679ed24beedf88be715ddb866a862f"
)
assert len(base) == len({r["word"].lower() for r in base}) == 2000
p = np.array([[float(r["p" + str(j)]) for j in range(1, 6)] for r in base])
mass = np.sort(p[:, 3:].sum(1))
gate = (mass[664] + mass[665]) / 2
assert gate == 0.11819232213788639
target = np.array([67, 199, 399, 537, 798])


def fit(c, t, tol):
    n, k = c.shape
    assert sum(t) == n
    if tol is None:
        return np.zeros(k)
    delta = t * tol // 100
    a = sparse.kron(np.ones((1, n)), sparse.eye(k))
    res = linprog(
        c.ravel(),
        A_ub=sparse.vstack([a, -a]),
        b_ub=np.r_[t + delta, -t + delta],
        A_eq=sparse.kron(sparse.eye(n), np.ones((1, k))),
        b_eq=np.ones(n),
        method="highs-ds",
        options={"dual_feasibility_tolerance": 1e-10},
    )
    assert res.success and np.max(abs(res.x - res.x.round())) < 1e-7
    choice = res.x.reshape(n, k).argmax(1)
    size = np.bincount(choice, minlength=k)
    assert np.all(abs(size - t) <= delta)
    # Transfer a maximum-margin point of the optimal dual face.
    bounds = [
        (None if m == lo else 0, None if m == hi else 0)
        for m, lo, hi in zip(size, t - delta, t + delta)
    ]
    mat = []
    b = []
    for i in range(k):
        for j in range(k):
            if i == j:
                continue
            mat.append(np.r_[np.eye(k)[i] - np.eye(k)[j], 1])
            b.append(min(c[choice == i, j] - c[choice == i, i]))
    mid = linprog(
        np.r_[np.zeros(k), -1],
        A_ub=mat,
        b_ub=b,
        bounds=bounds + [(0, None)],
        options={"primal_feasibility_tolerance": 1e-10},
    )
    assert mid.success
    shift = mid.x[:-1]
    assert np.array_equal((c + shift).argmin(1), choice)
    assert abs(c[np.arange(n), choice].sum() - res.fun) < 1e-6
    return shift


pool = p
panel = read(
    sample / "controls.csv", "b86b2015693690877e1d1b57016abee9be1a6a545c37066781b420da88bf7435"
)
assert len(panel) == 190 and {r["word"].lower() for r in panel}.isdisjoint(
    r["word"].lower() for r in base
)
bank = {}
for folder in [Path("build/grammar/run"), Path("build/grammar/extra/run")]:
    for r in read(folder / "scores.csv"):
        i, key = r["word_ids"], r["request"]
        d = json.loads((folder / "responses" / (key + ".json")).read_text())
        q = d["request"]
        if digest([i, "C", q]) != key:
            continue
        assert d.pop("checksum") == digest([key, d]) and i not in bank
        assert q["model"] == d["response"]["model"] == "nvidia-nemotron-3.5-decision-8b"
        a = d["response"]["answers"]["ro_score"]
        assert a["legend"] == dict(
            zip("01234", q["questions"]["ro_score"]["criteria"], strict=True)
        )
        bank[i] = (q["state"]["word"], [a["probabilities"][k] for k in "01234"])
assert len(bank) == 190 and all(bank[r["word_id"]][0] == r["word"] for r in panel)
p = np.array([bank[r["word_id"]][1] for r in panel])
assert np.allclose(p[:, 3:].sum(1), [float(r["p45"]) for r in panel], atol=1e-14, rtol=0)

both = np.vstack([pool, p])
assert (both >= 0).all() and np.max(abs(both.sum(1) - 1)) < 1e-6
groups = ["150", "50", "100", "all"]
masks = [np.array([g == "all" or r["cohort"] == g for r in panel]) for g in groups]
y = np.array([int(r["human"]) for r in panel])
cost = np.array([0, 0, 1, 4, 9])
previous = read(here.parent / "2026-12-28-risk/controls.csv")
assert [r["word_id"] for r in previous] == [r["word_id"] for r in panel]


def run(rep):
    idx = (
        np.arange(2000)
        if not rep
        else np.sort(np.random.default_rng(20261228 + rep).choice(2000, 1600, replace=False))
    )
    t = np.diff(np.r_[0, np.rint(target.cumsum() * len(idx) / 2000).astype(int)])
    score = both[:, 3:].sum(1)
    order = np.sort(score[idx])
    k = sum(t[:3])
    threshold = (order[k - 1] + order[k]) / 2
    rare = score >= threshold
    r = rare[idx]
    assert (~r).sum() == k
    rows = []
    preds = {}
    for a in [0, 0.05, 0.1, 0.25]:
        c = both @ np.array([0, a, 1, 4, 9])[abs(np.subtract.outer(np.arange(5), np.arange(5)))]
        train = c[idx]
        for gated in [False, True]:
            for tol in (None, 0, 10, 25, 50):
                name = ("gate" if gated else "global") + ("Free" if tol is None else str(tol))
                shift = (
                    np.r_[fit(train[~r, :3], t[:3], tol), fit(train[r, 3:], t[3:], tol)]
                    if gated
                    else fit(train, t, tol)
                )
                z = c + shift
                if gated:
                    z[rare[:, None] != (np.arange(5) >= 3)] = np.inf
                v = z.argmin(1) + 1
                control = v[2000:]
                if rep == 0 and a == 0:
                    assert list(control) == [int(row[name]) for row in previous]
                if rep == 0:
                    preds[f"{name}_{a}"] = v
                err = abs(control - y)
                sizes = np.bincount(v[:2000], minlength=6)[1:]
                rows.append(
                    dict(
                        rep=rep,
                        method=name,
                        alpha=a,
                        **{f"e{g}": sum(err[m] >= 2) for g, m in zip(groups, masks)},
                        loss=cost[err].sum(),
                        exact=sum(err == 0),
                        ge3=sum(err >= 3),
                        **{f"L{j + 1}": x for j, x in enumerate(sizes)},
                        gate=threshold,
                    )
                )
    return rows, preds


if __name__ == "__main__":
    rows, preds = run(0)
    save("full.csv", rows)
    save(
        "predictions.csv",
        [
            dict(
                word_id=r["word_id"],
                word=r["word"],
                group=r.get("cohort", "reference"),
                human=r.get("human", ""),
                **{key: v[j] for key, v in preds.items()},
            )
            for j, r in enumerate(base + panel)
        ],
    )
    with ProcessPoolExecutor(max_workers=4) as executor:
        for j, (batch, _) in enumerate(executor.map(run, range(1, 101)), 1):
            rows.extend(batch)
            if j % 10 == 0:
                print(j, flush=True)
                save("replicates.csv", rows)
