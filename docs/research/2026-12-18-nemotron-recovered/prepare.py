"""Prepare private paired inputs from the local pilot and frozen lexical index."""

import csv, json, runpy, sys
from pathlib import Path
from tempfile import TemporaryDirectory
from classificator.evaluation.audit_judge_evidence import GRAMMAR
from classificator.evaluation.dataset import _sha256
from classificator.evaluation.d1_publication import _rename_exclusive

root = Path("..")
idx = root / "lexical-index-2026-12-18/index-final/pilot"
docs = Path("docs/research/2026-12-18-lexical-index")
exp = runpy.run_path(str(docs.parent / "2026-12-18-nemotron-diacritics/experiment.py"))
report = json.loads((docs / "report.json").read_text())["pilot"]


def check():
    if {p.name: _sha256(p) for p in idx.glob("*.csv")} != report["sha256"]:
        raise ValueError("Changed index")


def read(name):
    with (idx / name).open() as f:
        return list(csv.DictReader(f))


check()
forms = {r["word"]: r for r in read("forms.csv") if r["status"] == "supported"}
senses = {(r["word"], r["pos"], r["sense_id"]): r for r in read("senses.csv")}


def project(row):
    parents = []
    p = row
    while p["parent"]:
        p = senses[row["word"], row["pos"], p["parent"]]
        parents.insert(0, p["definition"])
    tags = json.loads(row["tags"])
    return dict(
        pos=row["detail"],
        definition=row["definition"],
        context=parents,
        context_incomplete=False,
        number_restriction=row["number"],
        grammar=sorted({g.lower() for t in tags for g in GRAMMAR.findall(t)}),
        usage_labels=sorted(set(tags)),
    )


out = Path(sys.argv[1])
with TemporaryDirectory(dir=out.parent) as tmp:
    stage = Path(tmp) / "paired"
    stage.mkdir()
    rows = []
    for arm in ("control", "enriched"):
        (stage / arm).mkdir()
    for path in sorted((root / "nemotron-2026-12-18/records").glob("*.json")):
        orig = exp["variant"](json.loads(path.read_text())["request"], "original")
        w = orig["state"]["word"]
        if w not in forms:
            continue
        q = exp["variant"](orig, "original")
        items = q["state"]["evidence"]["senses"]
        if items:
            raise ValueError(w)
        ids = []
        for (word, pos, sid), r in senses.items():
            if word == w:
                if pos == "N" and r["gender_check"] != "match":
                    raise ValueError(sid)
                items.append(project(r))
                ids.append(sid)
        exp["variant"](q, "original")
        for arm, payload in [("control", orig), ("enriched", q)]:
            (stage / arm / path.name).write_text(json.dumps(payload, ensure_ascii=False))
        rows.append(
            dict(
                word_id=path.stem,
                word=w,
                missing_pos=forms[w]["missing"],
                senses=len(items),
                sense_ids="|".join(ids),
                control=exp["digest"](orig),
                enriched=exp["digest"](q),
            )
        )
    if (
        len(rows) != 14
        or {r["word"] for r in rows} != forms.keys()
        or sum(r["senses"] for r in rows) != 100
    ):
        raise ValueError("Incomplete pairs")
    with (stage / "pairs.csv").open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    check()
    _rename_exclusive(stage, out)
