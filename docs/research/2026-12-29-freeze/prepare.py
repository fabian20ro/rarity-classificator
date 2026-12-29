"""Offline-only. Freeze C and plan one request per active, unprotected LOC6 ID."""

import csv, json, hashlib, re, runpy, zipfile, gzip
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np
from classificator.loc6 import digest
from classificator.loc6_grammar import prompts
from classificator.loc6_nemotron import checked_receipt

if not __debug__:
    raise RuntimeError("Enable integrity checks")
d = Path(__file__).parent
out = Path("build/loc6-frozen-v1")
w = Path("build/variants-loc6")
v = d.parent / "2026-12-28-variants"
loc = Path.home() / "git/propozitii-nostime/build"


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def keyed(rows):
    a = {r["word_id"]: r for r in rows}
    assert len(a) == len(rows)
    return a


def write(name, rows):
    with (out / name).open("w") as f:
        wr = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)


def table(name):
    with (w / (name + ".csv")).open() as f:
        yield from csv.reader(f)


assert sha(w / "index.csv") == "7a91c20ae6980d9bb6733beae55eba94396bd80e88dcf59ada4f80b24d230ada"
assert (
    sha(v / "reference300.csv")
    == "d5abc384315c1f856d915626b98c030b9f37617a86fc130ed722f31b2503eab9"
)
assert (
    sha(v / "confirmed.csv") == "b85537b0a892ad9df8ec4295eec12b45ed97ac08859d08d3f800c19af36d2af8"
)
assert sha(out / "gloss.csv") == "6734e79836ed6ae2f5fa5087098d1ccedbc793fcd7194278aefbbcc9ab1dc7e8"
for p, h in json.loads((w / "manifest.json").read_text()).items():
    assert sha(Path(p)) == h
inv = keyed(read(w / "index.csv"))
assert len(inv) == 87111
history = {r["word"].lower(): r for r in read(v / "reference300.csv")}
confirmed = keyed(read(v / "confirmed.csv"))
controls = keyed(read(v / "controls190.csv"))
assert len(history) == 300 and len(controls) == 190 and len(confirmed) == 6
assert all(
    inv[i]["word"] == r["word"] and history[r["word"].lower()]["human"] == r["human"]
    for i, r in controls.items()
)
assert all(
    (inv[i]["word"], inv[i]["code"], r["human"]) == (r["word"], r["code"], "4")
    for i, r in confirmed.items()
)
assert all((r["word"].lower() in history) == (r["historic"] == "1") for r in inv.values())
audit = {r["word_id"]: r["action"] for r in read(d.parent / "2026-12-28-audit99/audit.csv")}
for r in read(d.parent / "2026-12-29-audit23/audit.csv"):
    action = "propune 4" if r["decision"] == "4" else "amână"
    assert audit.setdefault(r["word_id"], action) == action
assert len(audit) == 121
# Transfer the actual tested external offsets, without fitting to human labels.
g = runpy.run_path(str(d.parent / "2026-12-28-penalty/grid.py"))
loss = [0, 0.1, 1, 4, 9]
cost = g["both"] @ np.array(loss)[abs(np.subtract.outer(np.arange(5), np.arange(5)))]
shift = g["fit"](cost[:2000], g["target"], 25)
prior = keyed(read(d.parent / "2026-12-29-combined/predictions.csv"))
assert list((cost + shift).argmin(1) + 1) == [
    int(prior[r["word_id"]]["risk0.1"]) for r in g["base"] + g["panel"]
]
trees = {i: t for i, t, state in table("Tree") if state == "0"}
syn = defaultdict(list)
for i, t, k in table("Relation"):
    if k == "1" and t in trees:
        syn[i].append(trees[t])
with (out / "gloss.csv").open() as f:
    gloss = {
        i: re.sub(r"\[\d+\*?\]|[$#@]|\^\d+", "", s or ", ".join(syn[i][:3]))
        for i, s in csv.reader(f)
    }
assert len(gloss) == 142496
assert sha(loc / "loc.tsv") == "c1c1eadc0f6b1ae2499bf59d41e9b6710216a42fa974ff4682d01ceb23c5129b"
assert (
    sha(loc / "loc-flexiuni-6.0.zip")
    == "f3280289d2d01674a3615ae17370abe3c374c7f7523e24b4eb5927e2043e1b90"
)
with zipfile.ZipFile(loc / "loc-flexiuni-6.0.zip") as z:
    forms = set(z.read(z.namelist()[0]).decode().splitlines())
opts = defaultdict(set)
for line in (loc / "loc.tsv").read_text().splitlines():
    _, typ, _, res, x, gen, x1, x2, _, status = line.split("\t")
    if not gen and typ not in ("A", "PT", "I"):
        continue
    j = int(bool(gen))
    flex = (x1, x2)[j] if status.split(",")[j] == "ok" else ""
    opts[x, gen or "A"].add((res, flex))
cache = defaultdict(dict)
for source, pin in [
    ("percentile2000", "98973fe3e1d88b1d649c064e41dc5fde1a29f21f1c0ea9d6a8c2e13c846b7ec1"),
    ("nemo640", "7a6eabb676e41017bef82563bdbe6e7a9cbc83e1fc30509e141b4ad3bac78d5b"),
]:
    b = Path("build") / source
    assert sha(b / "requests.json") == pin
    bank = json.loads((b / "requests.json").read_text())
    for row in read(b / "all.csv"):
        i = row["word_id"]
        assert (
            all(row[k] == inv[i][k] for k in ("word", "type", "gender"))
            and row.get("identity", inv[i]["identity"]) == inv[i]["identity"]
        )
        arm, q = next(iter(bank[i].items()))
        cache[i][digest([i, arm, q])] = source
for r in read(Path("build/percentile2000/loc.csv")):
    if r["inflection"] in forms and not any(y for _, y in opts[r["word"], r["code"]]):
        opts[r["word"], r["code"]] = {(r["restriction"], r["inflection"])}
for r in read(Path("build/percentile2000/verified.csv")):
    code = next(
        x["code"] for x in read(Path("build/percentile2000/loc.csv")) if x["word"] == r["word"]
    )
    if r["inflection"] in forms:
        opts[r["word"], code] = {("", r["inflection"])}

# Mixed links retain only senses of main entries, as in the sample.
entry_trees = defaultdict(set)
for tree, entry in table("TreeEntry"):
    entry_trees[entry].add(tree)
sense_tree = {i: t for i, _, _, t, _ in table("Meaning")}


def make(r):
    x, c = r["word"], r["code"]
    if x not in forms:
        return None
    choices = sorted(opts[x, c], key=lambda z: (not z[1], z))
    if c == "V":
        res, inf = "", ""
    elif not choices:
        return None
    else:
        res, inf = choices[0]
    if inf and inf not in forms:
        return None
    if res == "V" and inf:
        res = ""
    if res not in ("", "P", "S") or (c == "A" and not inf):
        return None
    single = not inf and not res and c in "FMN"
    l = dict(
        word=x,
        code=c,
        inflection=inf,
        restriction="S" if single else res,
        masculine="masculin:",
        feminine="feminin:",
    )
    definitions = {}
    main_trees = set()
    for link in filter(None, r["links"].split("|")):
        _, entry, main = link.split(":")
        if main == "1":
            main_trees.update(entry_trees[entry])
    for m in sorted(filter(None, r["sense_ids"].split("|")), key=int):
        if r["match"] == "mixed" and sense_tree[m] not in main_trees:
            continue
        if gloss[m].strip():
            definitions.setdefault(gloss[m], m)
    senses = list(definitions)[:3]
    arm = "C" if senses else "B"
    q = prompts(r, l, senses)[arm]
    if single:
        q["state"]["evidence"]["probe"] = ("o " if c == "F" else "un ") + x
    return arm, q, "|".join(definitions[s] for s in senses), single


fw = {r["word_id"]: r for r in read(Path("build/loc6-fineweb/index/loc6.csv"))}
co = Counter()
cop = Path("../d1/corola-2026-10-28/corola_word_freq_all_lowercase.tsv")
assert sha(cop) == "ce262fea71d16e3b0d024527054c9ddf321fa59690e492abb8e9056517aa6859"
wanted = {r["word"].casefold() for r in inv.values() if r["eligible"] == "1"}
with cop.open() as f:
    for line in f:
        x, n = line.rstrip().rsplit("\t", 1)
        key = x.casefold().translate(str.maketrans("şţ", "șț"))
        if key in wanted:
            co[key] += int(n)
duplicates = Counter((r["word"], r["code"]) for r in inv.values())


def route(i, r):
    if i in confirmed or i in controls:
        return "human_id"
    if r["historic"] == "1":
        return "human_hold"
    if i in audit:
        return {"propune 4": "floor4", "menține": "retain", "amână": "review"}[audit[i]]
    if r["eligible"] == "1":
        if int(fw[i]["host_count"]) >= 2 or co[r["word"].casefold()] >= 319:
            return "review"
        return "floor4"
    if r["match"] in ("mixed", "secondary_review", "confirmed"):
        return "ambiguous"
    return "base"


plan = []
pending = []
reuse = []
protected = []
template = None
for i, r in inv.items():
    path = route(i, r)
    entry = dict(
        word_id=i,
        identity=r["identity"],
        revision=r["revision"],
        word=r["word"],
        code=r["code"],
        policy=path,
        source=audit.get(i, r["match"]),
        primary=r["primary_form"],
        hosts=fw[i]["host_count"],
        variant_co=co[r["word"].casefold()] if r["eligible"] == "1" else "",
        same_word_pos=duplicates[r["word"], r["code"]],
        job="",
        request="",
        arm="",
        senses="",
        single="",
    )
    plan.append(entry)
    if path.startswith("human"):
        entry["job"] = "protected"
        protected.append(
            dict(
                **entry,
                human_id=(confirmed.get(i) or controls.get(i) or {}).get("human", ""),
                form_reference=history.get(r["word"].lower(), {}).get("human", ""),
            )
        )
        continue
    result = make(r)
    if not result:
        entry["job"] = "blocked"
        continue
    arm, q, senses, single = result
    common = {k: q[k] for k in ("model", "questions")}
    if template is None:
        template = common
    assert common == template
    key = digest([i, arm, q])
    entry.update(arm=arm, request=key, senses=senses, single=int(single))
    if key in cache[i]:
        source = cache[i][key]
        rec = checked_receipt(Path("build") / source / "run/responses" / (key + ".json"))
        assert rec["request"] == q and rec["response"]["model"] == q["model"]
        ans = rec["response"]["answers"]["ro_score"]
        assert ans["legend"] == dict(
            zip("01234", q["questions"]["ro_score"]["criteria"], strict=True)
        )
        p = [ans["probabilities"][x] for x in "01234"]
        assert len(ans["probabilities"]) == 5 and min(p) >= 0 and abs(sum(p) - 1) < 1e-6
        entry["job"] = "reuse"
        reuse.append(
            dict(word_id=i, request=key, source=source, **{f"p{j}": n for j, n in enumerate(p, 1)})
        )
    else:
        entry["job"] = "pending"
        pending.append(
            dict(
                word_id=i,
                request=key,
                arm=arm,
                state=json.dumps(q["state"], ensure_ascii=False, sort_keys=True),
            )
        )
print(
    Counter(r["job"] for r in plan),
    Counter(r["policy"] for r in plan),
    Counter(r["source"] for r in reuse),
    Counter(r["code"] for r in plan if r["job"] == "blocked"),
)
write("plan.csv", plan)
for name, rows in [
    ("pending", pending),
    ("protected", protected),
    ("reused", reuse),
    ("blocked", [r for r in plan if r["job"] == "blocked"]),
    ("review", [r for r in plan if r["policy"] in ("review", "retain", "ambiguous")]),
]:
    if rows:
        write(name + ".csv", rows)
(out / "template.json").write_text(json.dumps(template, ensure_ascii=False, indent=2))
write("same-pos.csv", [r for r in plan if r["same_word_pos"] > 1])
write("competing.csv", [r for r in plan if r["policy"] in ("review", "retain")])
spec = dict(
    version="loc6-c-v1",
    loss=loss,
    quotas=g["target"].tolist(),
    tolerance=0.25,
    offsets=shift.tolist(),
    tie="lower",
    calibration="external2000",
    human="exclude all historic spellings and exact confirmations",
    review="hold snapshot for review, retain, ambiguous, blocked and duplicate spelling+POS",
    floor="max(4, risk) only on released floor4 IDs",
    upload_allowed=False,
    serial=True,
)
(out / "policy.json").write_text(json.dumps(spec, indent=2))
