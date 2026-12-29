"""Paired LOC6 grammar probes for native Score."""

from copy import deepcopy
from math import comb

from .loc6_nemotron import request


def prompts(row, loc, senses):
    a = request(row)
    selected = row.get("selected_pos", "").split(" · ")[0]
    if (
        row.get("witness_match", "1") != "1"
        or selected
        and selected not in a["state"]["evidence"]["valid_pos"]
    ):
        return {}
    if (
        loc["word"] != row["word"]
        or loc["code"] != (row["gender"] or row["type"])
        or (row["type"] != "N" and loc["restriction"])
        or (row["type"] == "A" and not (loc.get("masculine") and loc.get("feminine")))
        or loc["restriction"] not in ("", "P", "S")
        or (not loc["restriction"] and row["type"] != "V" and not loc["inflection"])
    ):
        raise ValueError("Invalid LOC6 inflection")
    b = deepcopy(a)
    b["questions"]["ro_score"]["instructions"] += (
        " Verifică uzul prin exemplul gramatical din probe. Evaluează doar cuvântul țintă."
    )
    w = row["word"]
    code = loc["code"]
    inf = loc["inflection"]
    if code == "V":
        probe = "a " + w
    elif loc["restriction"] in ("S", "P"):
        probe = "numai " + ("singular" if loc["restriction"] == "S" else "plural") + ": " + w
    elif code == "A":
        probe = f"{loc['masculine']} {w}, {loc['feminine']} {inf}"
    else:
        probe = (
            ("o " if code == "F" else "un ") + w + (", doi " if code == "M" else ", două ") + inf
        )
    b["state"]["evidence"]["probe"] = probe
    if not senses:
        return dict(A=a, B=b)
    c = deepcopy(b)
    c["state"]["evidence"]["senses"] = senses
    d = deepcopy(c)
    d["questions"]["ro_score"]["instructions"] += (
        " Atenție la omografe. Ignoră aparițiile care aparțin altei leme, inclusiv forme articulate și conjugate ale altor cuvinte. Nu transfera familiaritatea sinonimelor ori a variantelor mai uzuale."
    )
    return dict(A=a, B=b, C=c, D=d)


def execute(work, bank, count, collect=None):
    from .loc6 import digest, read
    from .loc6_nemotron import runner, checked_receipt

    pairs = [(i, k, q) for i in sorted(bank, key=int) for k, q in bank[i].items()]
    jobs = []
    for (i, k, q), n in zip(pairs, count([v[2] for v in pairs]), strict=True):
        if not 0 < n <= 3584:
            raise ValueError("Invalid token budget")
        jobs.append(
            (
                dict(
                    word=q["state"]["word"],
                    word_ids=i,
                    request=digest([i, k, q]),
                    # Legacy B ends in probe (+105). Frozen sorted evidence ends in valid_pos (+106).
                    tokens=n
                    - int(k == "B" and list(q["state"]["evidence"]) == ["valid_pos", "probe"]),
                ),
                q,
            )
        )
    keys = {id(q): r["request"] for r, q in jobs}

    def sealed(q):
        rec = collect(q)
        return dict(rec, checksum=digest([keys[id(q)], rec]))

    for path in (work / "responses").glob("*.json"):
        checked_receipt(path)
    runner["execute"](jobs, work, sealed if collect else None)
    result = {i: {} for i in bank}
    for (i, k, _), row in zip(pairs, read(work / "scores.csv"), strict=True):
        result[i][k] = int(row["level"])
    return result


def metrics(levels, results, arm):
    pairs = list(zip(levels, results, strict=True))
    if not pairs or any(
        type(x) != int or x not in range(1, 6) for y, r in pairs for x in (y, r["A"], r[arm])
    ):
        raise ValueError("Invalid paired sample")

    def severe(k):
        return {i for i, (y, r) in enumerate(pairs) if abs(y - r[k]) >= 2}

    def cell(yhat, truth):
        return sum(r[arm] == yhat and y == truth for y, r in pairs)

    errors = [abs(y - r[arm]) for y, r in pairs]
    before, after = severe("A"), severe(arm)
    # Exact two-sided McNemar test, descriptive for this selected sample.
    changed = len(before ^ after)
    tail = min(len(before - after), len(after - before))
    p = min(1.0, 2 * sum(comb(changed, j) for j in range(tail + 1)) / 2**changed)
    return dict(
        n=len(pairs),
        paired_p=round(p, 8),
        major=len(after),
        fixed=len(before - after),
        introduced=len(after - before),
        exact=errors.count(0),
        mae=round(sum(errors) / len(errors), 4),
        true4=levels.count(4),
        exact4=cell(4, 4),
        four_to_five=cell(5, 4),
        true5=levels.count(5),
        exact5=cell(5, 5),
        five_to_four=cell(4, 5),
        major4=sum(levels[i] == 4 for i in after),
        major5=sum(levels[i] == 5 for i in after),
    )


def compare(refs, results):
    by_id = {r["word_id"]: r for r in refs}
    if (
        not results
        or len(by_id) != len(refs)
        or not results.keys() <= by_id.keys()
        or any(set(x) not in (set("AB"), set("ABCD")) for x in results.values())
    ):
        raise ValueError("Invalid reference or arm membership")
    groups = {"AB": list(results)}
    for i, arms in results.items():
        if "D" in arms:
            r = by_id[i]
            for key in ("all", r["cohort"], r["type"]):
                groups.setdefault(key, []).append(i)
    return {
        name: {
            k: metrics([int(by_id[i]["human"]) for i in ids], [results[i] for i in ids], k)
            for k in ("AB" if name == "AB" else "ABCD")
        }
        for name, ids in groups.items()
    }
