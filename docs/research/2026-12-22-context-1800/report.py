"""Form-level audit of existing evidence only. No human scores or model requests."""

import csv
import json
import re
import runpy
import sys
from collections import Counter, defaultdict
from pathlib import Path

from classificator.evaluation.dataset import _game_key, _lexeme, _sha256, _write_csv
from classificator.evaluation.lexical_index import HEADER, headings
from classificator.evaluation.local_evidence import _loc

root, work, cache, out = map(Path, sys.argv[1:])
here = Path(__file__).resolve().parent
strict = runpy.run_path(str(here.parent / "2026-12-18-nemotron-strict/prepare.py"))
if not __debug__:
    raise RuntimeError("Assertions required")
hashes = {}


def read(path):
    hashes[path.name if path.parent == work else str(path.relative_to(root))] = _sha256(
        path
    )
    with path.open(newline="") as f:
        yield from csv.DictReader(f)


targets = {r["word"]: r for r in read(work / "targets.csv")}
assert len(targets) == 1800
idx = root / "nemotron-coverage-2026-12-18/index"
loc = {r["word"]: r for r in read(idx / "forms.csv")}
locfile = root / "independent-evidence-2026-10-30/inputs/loc.txt"
hashes["loc.txt"] = _sha256(locfile)
pos = _loc(locfile)
paradigms = defaultdict(set)
for line in locfile.read_text().splitlines():
    f = line.split()
    if len(f) < 2:
        continue
    w = _lexeme(re.sub("[A-Z]+$", "", f[0]).replace("'", "").replace("’", ""))
    if w in targets:
        paradigms[w].add(tuple(f))
snapshot = (
    root / "nemotron-batch-2026-12-22/production-2026-12-22/post-0vepmy9j/snapshot.csv"
)
db = defaultdict(list)
for r in read(snapshot):
    if r["word"] in targets:
        db[r["word"]].append(r["type"])
sources = defaultdict(set)
entries = defaultdict(set)
pages = {}
for r in read(idx / "sources.csv"):
    w = r["word"]
    if w not in targets:
        continue
    key = strict["key"](r)
    p = (
        cache
        if r["kind"] == "cache"
        else root / "pilot-2026-10-17" / r["kind"] / "sources"
    ) / r["file"]
    if p not in pages:
        assert _sha256(p) == r["sha256"], p.name
        html = (
            json.loads(p.read_text())["html"] if r["kind"] == "cache" else p.read_text()
        )
        pages[p] = [
            (h, frag) for frag in HEADER.finditer(html) for h in headings(frag.group())
        ]
    for h, frag in pages[p]:
        if h == w:
            entries[w].add(" ".join(re.sub("<[^>]+>", " ", frag.group()).split()))
    sources[key].add(r["sha256"])
sense = {strict["key"](r): r for r in read(idx / "senses.csv") if r["word"] in targets}
valid = defaultdict(list)
rejected = defaultdict(Counter)
for key, r in sense.items():
    w = r["word"]
    assert sources[key] and r["pos"] in pos[w] and _lexeme(r["heading"]) == w
    item, reason = strict["project"](r, sense, set(loc[w]["loc_detail"].split("|")))
    if item:
        valid[w].append(r)
    else:
        rejected[w][reason] += 1
for r in read(idx / "excluded.csv"):
    if r["word"] in targets:
        rejected[r["word"]][r["status"]] += 1
older = defaultdict(set)
for r in read(root / "1000-judges-2026-10-31/inputs-final/provenance.csv"):
    if r["word"] in targets and r["context_status"] == "usable_source_bounded":
        older[r["word"]].add(r["sense_id"])
for f in [
    "nemotron-sense-100-2026-12-18/predictions.csv",
    "nemotron-extra-81-2026-12-18/predictions.csv",
    "nemotron-transfer-156-2026-12-19/predictions.csv",
    "nemotron-135-2026-12-22/results/votes.csv",
    "nemotron-strict-2026-12-18/audit50/audit.csv",
]:
    assert not {r["word"] for r in read(root / f)} & targets.keys()
texts = defaultdict(set)
docs = defaultdict(dict)
for r in read(work / "docs.csv"):
    texts[r["word"]].add(" ".join(r["context"].split()))
    docs[r["word"]][r["document"]] = r["host"]
assert all(len(docs[w]) == 2 for w in targets)
obs = defaultdict(list)
tag = {"NOUN": "N", "VERB": "V", "ADJ": "A", "INTJ": "I"}
for row, lang in zip(read(work / "pos.csv"), read(work / "language.csv"), strict=True):
    w = row["word"]
    assert all(row[k] == lang[k] for k in ("word", "document", "offset"))
    code = tag.get(row["pos"])
    lemma = _lexeme(row["lemma"])
    morph = row["morph"]
    part = "VerbForm=Part" in morph
    clean = lang["whole"] == lang["local"] == "ro" and not lang["quality"]
    direct = clean and code in pos[w] and lemma == w and not part
    options = set()
    if direct:
        for s in valid[w]:
            if s["pos"] != code:
                continue
            if s["number"] and "Number=" + s["number"].title()[:4] not in morph:
                continue
            if code == "N":
                # Romanian neuters pattern with masculine singular and feminine plural.
                detail = s["detail"]
                if (
                    "masculin" in detail
                    and "feminin" not in detail
                    and "Gender=Fem" in morph
                ):
                    continue
                if (
                    "feminin" in detail
                    and "masculin" not in detail
                    and "Gender=Masc" in morph
                ):
                    continue
                if "neutru" in detail and (
                    ("Number=Sing" in morph and "Gender=Fem" in morph)
                    or ("Number=Plur" in morph and "Gender=Masc" in morph)
                ):
                    continue
            options.add(code + ":" + s["sense_id"])
    other = clean and not part and lemma != w and code in pos.get(lemma, set())
    obs[w].append(
        dict(
            **row,
            whole=lang["whole"],
            local=lang["local"],
            quality=lang["quality"],
            host=docs[w][row["document"]],
            clean=clean,
            direct=direct,
            part=part,
            other=lemma if other else "",
            options=options,
            art=other and code == "N" and "Definite=Def" in morph,
        )
    )


def hosts(rows):
    return len({r["host"] for r in rows})


def repeated(rows, k):
    return sorted(
        v
        for v in {r[k] for r in rows if r[k]}
        if hosts(r for r in rows if r[k] == v) >= 2
    )


mentions = {}
for row in read(root / "local-source-audit-2026-10-24/inventory-evidence.csv"):
    if row["word"] in targets:
        count = int(row["rebus_other_definition_count"])
        assert mentions.setdefault(row["word"], count) == count
forms = []
for w, t in targets.items():
    assert paradigms[w] and pos[w] == set(loc[w]["loc"].split("|"))
    assert len(db[w]) == int(t["ids"])
    rs = obs[w]
    good = [r for r in rs if r["clean"]]
    direct = [r for r in good if r["direct"]]
    part = [r for r in good if r["part"]]
    options = set().union(*(r["options"] for r in rs))
    common = {
        s
        for s in options
        if len(texts[w]) == 2 and hosts(r for r in rs if s in r["options"]) >= 2
    }
    match = hosts(direct) == 2
    repeated_pos = repeated(direct, "pos")
    alternate = repeated(good, "other")
    rawpos = "|".join(sorted(set(db[w])))
    ambiguity = len(entries[w]) > 1 or len(paradigms[w]) > 1 or len(pos[w]) > 1
    pairs = repeated(part, "lemma")
    verb_pair = any("V" in pos.get(k, set()) for k in pairs)
    priority = (
        t["route"] == "fallback"
        and len(texts[w]) == 2
        and match
        and not ambiguity
        and not part
        and all(r["direct"] for r in rs)
        and len({r["document"] for r in rs}) == 2
    )
    cache_state = ""
    if priority:
        path = cache / (_game_key(w) + ".json")
        cache_state = "absent"
        if path.is_file():
            html = json.loads(path.read_text())["html"]
            cache_state = "exact_heading" if w in headings(html) else "no_exact_heading"
            hashes["cache/" + path.name] = _sha256(path)
    forms.append(
        dict(
            **t,
            pool_cache=cache_state,
            rebus_mentions=mentions.get(w, ""),
            common_ids="|".join(sorted(common)),
            db_pos=rawpos,
            loc=loc[w]["loc"],
            detail=loc[w]["loc_detail"],
            paradigms=len(paradigms[w]),
            headings=len(entries[w]),
            senses=len(valid[w]),
            other_archive=len(older[w]),
            excluded=str(dict(rejected[w])),
            docs=len(docs[w]),
            distinct_hosts=len(set(docs[w].values())),
            clean_hosts=hosts(good),
            direct_hosts=hosts(direct),
            same_pos="|".join(repeated_pos),
            shared_candidates=len(common),
            single_candidate=int(len(common) == 1),
            part_hosts=hosts(part),
            part_lemmas="|".join(sorted({r["lemma"] for r in part})),
            same_part="|".join(repeated(part, "lemma")),
            alternate="|".join(alternate),
            article_hosts=hosts(r for r in good if r["art"]),
            ambiguous=int(ambiguity),
            duplicate_snippet=int(len(texts[w]) < 2),
            part_verb_loc=int(verb_pair),
            conservative_pool=int(priority),
            l1=int(t["level"] == "1"),
            multi_pos=int(len(pos[w]) > 1),
            db_pos_diff=int(set(db[w]) != pos[w]),
            multiple_entries=int(len(entries[w]) > 1),
            multiple_paradigms=int(len(paradigms[w]) > 1),
            any_part=int(bool(part)),
            two_part=int(hosts(part) == 2),
            two_direct=int(match),
            two_clean=int(hosts(good) == 2),
            two_sites=int(len(set(docs[w].values())) == 2),
            has_sense=int(bool(valid[w])),
            multiple_senses=int(len(valid[w]) > 1),
            shared=int(bool(common)),
            same_alternate=int(bool(alternate)),
            two_article=int(hosts(r for r in good if r["art"]) == 2),
        )
    )
print(len(pages), len(sense), sum(map(len, valid.values())), len(obs), len(forms))
fields = list(forms[0])[list(forms[0]).index("ambiguous") :]
stats = []
for route in ["spelling", "fallback", "all"]:
    rows = [r for r in forms if route in ("all", r["route"])]
    stats.append(
        dict(
            route=route,
            n=len(rows),
            ids=sum(int(r["ids"]) for r in rows),
            **{k: sum(r[k] for r in rows) for k in fields + ["single_candidate"]},
            same_pos=sum(bool(r["same_pos"]) for r in rows),
            same_part=sum(bool(r["same_part"]) for r in rows),
            any_article=sum(r["article_hosts"] > 0 for r in rows),
        )
    )
print(stats)
details = [
    dict(r, options="|".join(sorted(r["options"]))) for rs in obs.values() for r in rs
]
_write_csv(work / "occurrences.csv", list(details[0]), details)
assert len(obs) == 1800 and len(details) == 3679
pin = here / "results/inputs.json"
if pin.exists():
    assert hashes == json.loads(pin.read_text())
out.mkdir(exist_ok=True)
for name, rows in [("coverage", stats), ("forms", forms)]:
    with (out / (name + ".csv")).open("w", newline="") as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
(out / "inputs.json").write_text(json.dumps(hashes, sort_keys=True, indent=2) + "\n")
