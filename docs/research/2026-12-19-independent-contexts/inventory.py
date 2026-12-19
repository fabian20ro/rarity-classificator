"""Private document intersection and public replay of frozen audit coverage."""

from collections import Counter, defaultdict
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlparse

from classificator.evaluation.dataset import _sha256
from classificator.evaluation.d1_publication import _rename_exclusive

HERE = Path(__file__).resolve().parent
DOC = HERE.parent
pilot = runpy.run_path(str(DOC / "2026-12-18-nemotron-sense-100/compare.py"))
read, write = pilot["read"], pilot["write"]


def checked(path, digest):
    if _sha256(path) != digest:
        raise ValueError(f"Changed input {path.name}")
    return read(path)


def project(root, out):
    old = checked(
        root / "usage-evidence-2026-11-08/package/contexts.csv",
        "d56ea71ab8b125f879e9e4341c8146c12eca43acec09ffd16dd7f21882d4d72f",
    )
    pool = checked(
        root / "fineweb-50-2026-12-18/source/concordances.csv",
        json.loads((DOC / "2026-12-18-fineweb-50/results/report.json").read_text())[
            "concordances_sha256"
        ],
    )
    docs = {(r["word"], r["sha256"]) for r in pool}
    stages = {"pool": {d for _, d in docs}}
    for name, digest in [
        ("sense-100", "8f981a652ebf55824610a1ceb9c8ab8da05884513e95cf3071da3ac3dafdc44f"),
        ("extra-81", "700a0c974cf312672b19697b69ccc3d2449b0020cd6ed85ed96fa9731f1df099"),
    ]:
        private = checked(root / f"nemotron-{name}-2026-12-18/predictions.csv", digest)
        folder = DOC / f"2026-12-18-nemotron-{name}"
        public = checked(
            folder / "predictions.csv", (folder / "predictions.sha256").read_text().strip()
        )
        if {(r["request"], r["word"]) for r in private} != {
            (r["request"], r["word"]) for r in public
        } or any((r["word"], r["document"]) not in docs for r in private):
            raise ValueError("Unbound prediction")
        stages[name] = {r["document"] for r in private}
    if {r["word"] for r in old} & {w for w, _ in docs}:
        raise ValueError("Shared form")
    if {r["context"] for r in old} & {r["context"] for r in pool}:
        raise ValueError("Shared snippet")
    hosts = {urlparse(r["url"]).hostname for r in pool}
    ids = {}
    rows = []
    for r in sorted(old, key=lambda r: r["context_id"]):
        d = r["document_sha256"]
        rows.append(
            dict(
                context_id=r["context_id"],
                doc_group=ids.setdefault(d, len(ids) + 1),
                decision=r["decision"],
                shared_host=int(urlparse(r["url"]).hostname in hosts),
                **{k: int(d in v) for k, v in stages.items()},
            )
        )
    write(out, rows)


def summary(rows):
    counts = Counter(r["word"] for r in rows)
    return dict(
        contexts=len(rows),
        forms=len(counts),
        paired_forms=sum(n == 2 for n in counts.values()),
        documents=len({r["doc_group"] for r in rows}),
        **{
            k: sum(r["decision"] == k for r in rows) for k in ("eligible", "rejected", "unresolved")
        },
    )


def replay(out):
    index = checked(HERE / "overlap.csv", (HERE / "overlap.sha256").read_text().strip())
    references = checked(
        DOC / "2026-11-09-d1-occurrence-sense/comparison.csv",
        "a32ec45a8f428d909fa20851eabe952e4bb21d024155d8972745ee428c2b1329",
    )
    pos = checked(
        DOC / "2026-11-09-spacy-pos/comparison.csv",
        "6a6dae9c9f1e281ae5431507e615f54b6ebb221a9c98bc7264cbf273552c34be",
    )
    hits = checked(
        DOC / "2026-11-09-occurrence-evidence/occurrences.csv",
        "cc73c751c09dc06ee3d828a171112c1f125d7dfba083fdc8fb24bd59f87d3f47",
    )
    binding = defaultdict(list)
    for h in hits:
        binding[h["context_id"]].append(h["binding_status"])
    refs = {r["context_id"]: r for r in references}
    tags = {r["context_id"]: r for r in pos}
    if len(index) != 321 or refs.keys() != tags.keys() or refs.keys() != binding.keys():
        raise ValueError("Incomplete context grid")
    rows = []
    for item in index:
        key = item["context_id"]
        r = refs.pop(key)
        t = tags[key]
        if (r["word"], r["reference"]) != (t["word"], t["reference"]) or r["reference"] != {
            "eligible": "compatible",
            "rejected": "incompatible",
            "unresolved": "unclear",
        }[item["decision"]]:
            raise ValueError("Reference mismatch")
        if item["pool"] == "1":
            status = "shared_document"
        elif item["decision"] == "unresolved":
            status = "unresolved"
        elif int(r["max_candidates"]) == 0:
            status = "no_definition"
        elif t["alignment"] != "unique":
            status = "not_unique"
        elif t["category_compatibility"] != "compatible" or binding[key] != ["candidates_only"]:
            status = "no_pos_binding"
        else:
            status = "proxy"
        if status == "proxy" and (r["native_calls"], r["occurrences"]) != ("1", "1"):
            raise ValueError("Missing single occurrence D1 control")
        rows.append(
            dict(
                **item,
                word=r["word"],
                cohort=r["cohort"],
                candidates=r["max_candidates"],
                status=status,
            )
        )
    results = []
    for cohort in ("all", "150", "50"):
        group = [r for r in rows if cohort == "all" or r["cohort"] == cohort]
        for stage, condition in [
            ("original", lambda r: True),
            ("outside_100", lambda r: r["sense-100"] == "0"),
            ("outside_181", lambda r: r["sense-100"] == r["extra-81"] == "0"),
            ("outside_pool", lambda r: r["pool"] == "0"),
            ("resolved", lambda r: r["pool"] == "0" and r["decision"] != "unresolved"),
            ("proxy", lambda r: r["status"] == "proxy"),
            ("new_host", lambda r: r["status"] == "proxy" and r["shared_host"] == "0"),
        ]:
            results.append(
                dict(cohort=cohort, stage=stage, **summary([r for r in group if condition(r)]))
            )
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "results"
        stage.mkdir()
        write(stage / "inventory.csv", rows)
        write(stage / "coverage.csv", results)
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    (project if len(sys.argv) == 3 else replay)(*map(Path, sys.argv[1:]))
