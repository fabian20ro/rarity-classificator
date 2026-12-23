"""Exploratory offline sensitivity checks. Inputs are archived CSVs only."""

import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from wordfreq import get_frequency_dict

from classificator.evaluation.dataset import _game_key
from classificator.evaluation.wordfreq_source import _normalize

root, out = map(Path, sys.argv[1:])
here = Path(__file__).resolve().parent
inputs = {}
if not __debug__:
    raise RuntimeError("Assertions required")


def read(name):
    p = here.parent / name if name.startswith("2026-") else root / name
    inputs[name] = hashlib.sha256(p.read_bytes()).hexdigest()
    with p.open(newline="") as stream:
        yield from csv.DictReader(stream)


def table(name, cols):
    data = {}
    for r in read(name):
        values = tuple(r[k] for k in cols)
        assert data.setdefault(r["word"], values) == values
    return data


def write(name, rows):
    with (out / name).open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


forms = table(
    "nemotron-coverage-2026-12-18/results/inventory.csv",
    ["exact_frequency", "inventory_alt", "wordfreq_alt", "action"],
)
loc = table("nemotron-coverage-2026-12-18/index/forms.csv", ["loc", "status"])
fw = table(
    "fineweb-2026-10-26/source/frequencies.csv", ["host_count", "count", "token_total"]
)
co = table("corola-2026-10-28/source/frequencies.csv", ["count", "token_total"])
rebus = table(
    "local-source-audit-2026-10-24/inventory-evidence.csv",
    ["rebus_other_definition_count"],
)
strict = {
    r["word"]
    for r in read("nemotron-prompts16-2026-12-20/recheck60/priority/proposals.csv")
}
assert (
    len(strict) == 9546
    and len(forms) == 75147
    and forms.keys() == loc.keys() == fw.keys() == co.keys() == rebus.keys()
)
refs = {r["word"]: r for r in read("2026-12-22-final-audit/results/predictions.csv")}
assert len(refs) == 200 and refs.keys() == {
    w for w in forms if forms[w][3] == "protected"
}
old = table("usage-evidence-2026-11-08/inputs-reviewed/lexical.csv", ["evidence_json"])
contexts = defaultdict(Counter)
for x in read("usage-evidence-2026-11-08/package/contexts.csv"):
    contexts[x["word"]][x["decision"]] += 1
freq = {_normalize(k): v for k, v in get_frequency_dict("ro", "best").items()}
groups = defaultdict(set)
for w in set(forms) | freq.keys():
    groups[_game_key(w)].add(w)


def variants(w):
    return sorted(
        k
        for k in groups[_game_key(w)]
        if k != w
        and len(k) == len(w)
        and all(
            x == y or (x in "ăâîșț" and _game_key(x).lower() == y) for x, y in zip(k, w)
        )
    )


snap = "nemotron-batch-2026-12-22/production-2026-12-22/post-0vepmy9j/snapshot.csv"
levels = defaultdict(list)
for row in read(snap):
    levels[row["word"]].append(int(row["rarity_level"]))
assert (
    inputs[snap] == "ca3e9d8924477c9b4664b2ccd35d8a396ecf6465239594e2e4249fb42b47d89a"
)
assert levels.keys() == forms.keys()
records = []
impact = Counter()
totals = Counter()
for w, (value, i, j, action) in forms.items():
    host, n, total = map(int, fw[w])
    count, size = map(int, co[w])
    rb = int(rebus[w][0])
    alt = int(i) + int(j) > 0
    ppm = count * 1e6 / size
    web = n * 1e6 / total
    if value and alt:
        scope = "spelling"
        rivals = variants(w)
        assert sum(k in forms for k in rivals) == int(i) and sum(
            k in freq for k in rivals
        ) == int(j)
        assert float(value) == freq[w]
        stronger = max((freq.get(k, 0) for k in rivals), default=0) > freq[w]
        rules = {
            "all_alt": True,
            "stronger": stronger,
            "web10": web >= 10 * ppm and web > 0,
            "stronger_web2": stronger and web >= 2 * ppm and web > 0,
        }
    elif (
        not value and w not in strict and (w not in refs or refs[w]["eligible"] == "0")
    ):
        scope = "fallback"
        rivals = []
        support = host >= 5 and not alt
        rules = {
            "hosts5": support,
            "corola_0.1": support and ppm >= 0.1,
            "corola_1": support and ppm >= 1,
            "rebus": support and rb > 0,
            "corola_rebus": support and ppm >= 0.1 and rb > 0,
        }
    else:
        continue
    for name, hit in dict(exposed=True, **rules).items():
        if hit:
            totals[scope, name, w in refs] += 1
            if w not in refs and name != "exposed":
                changed = sum(
                    x < 4 if scope == "spelling" else x == 4 for x in levels[w]
                )
                impact[scope, name, "forms"] += int(changed > 0)
                impact[scope, name, "ids"] += changed
    if w not in refs:
        continue
    r = refs[w]
    assert host == int(r["hosts"]) and alt == (r["spelling"] == "alt")
    if scope == "fallback":
        assert r["senses"] == "0" and r["final_oof"] == "4"
    senses = json.loads(old[w][0])["senses"]
    headings = sorted(
        {s.get("form_relation", {}).get("source_heading", "") for s in senses} - {""}
    )
    records.append(
        dict(
            word=w,
            cohort=r["cohort"],
            scope=scope,
            truth=int(r["truth"]),
            base=int(r["final_oof"]),
            frozen=int(r["final_frozen"]),
            pos=loc[w][0],
            index_status=loc[w][1],
            other_senses=len(senses),
            headings="|".join(headings),
            alternatives="|".join(rivals),
            wordfreq_ppm=round(float(value) * 1e6, 4) if value else "",
            web_ppm=round(web, 4),
            corola_ppm=round(ppm, 4),
            hosts=host,
            rebus=rb,
            eligible_contexts=contexts[w]["eligible"],
            rejected=contexts[w]["rejected"],
            signals="|".join(k for k, v in rules.items() if v),
        )
    )
assert Counter(r["scope"] for r in records) == {"spelling": 16, "fallback": 34}
summary = []
for scope, name in sorted({(s, n) for s, n, _ in totals if n != "exposed"}):
    for cohort in ["150", "50", "all"]:
        sample = [
            r for r in records if r["scope"] == scope and cohort in ("all", r["cohort"])
        ]
        for base in ("base", "frozen"):
            stats = Counter()
            for r in sample:
                b, t = r[base], r["truth"]
                p = b
                if name in r["signals"].split("|"):
                    p = b + int(b < 4) if scope == "spelling" else 3
                a, z = abs(b - t), abs(p - t)
                stats.update(
                    changed=int(b != p),
                    before=int(a >= 2),
                    after=int(z >= 2),
                    fixed=int(a >= 2 > z),
                    added=int(z >= 2 > a),
                    closer=int(z < a),
                    worse=int(z > a),
                    exact_lost=int(a == 0 < z),
                    exact_gained=int(z == 0 < a),
                    severe45=int(t >= 4 and z >= 2),
                    exact45_lost=int(t >= 4 and a == 0 < z),
                )
            summary.append(
                dict(
                    scope=scope,
                    signal=name,
                    cohort=cohort,
                    baseline=base,
                    n=len(sample),
                    **stats,
                    unlabelled_hits=totals[scope, name, False],
                )
            )
pin = here / "results/inputs.json"
if pin.exists():
    assert inputs == json.loads(pin.read_text())
out.mkdir()
write("exposed.csv", records)
write("metrics.csv", summary)
write(
    "coverage.csv",
    [
        dict(
            scope=s,
            signal=n,
            protected=totals[s, n, True],
            other=totals[s, n, False],
            change_forms=impact[s, n, "forms"] if n != "exposed" else "",
            change_ids=impact[s, n, "ids"] if n != "exposed" else "",
        )
        for s, n in sorted({(s, n) for s, n, _ in totals})
    ],
)
(out / "inputs.json").write_text(json.dumps(inputs, indent=2) + "\n")
