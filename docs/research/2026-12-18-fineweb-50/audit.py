"""Private replay validation and text-free per-form results."""

from collections import Counter, defaultdict
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlparse

from classificator.evaluation.dataset import _sha256
from classificator.evaluation.definition_frequency import TOKEN
from classificator.evaluation.d1_publication import _rename_exclusive

HERE = Path(__file__).resolve().parent
DOC = HERE.parent
collector = runpy.run_path(str(HERE / "collect.py"))
prior = runpy.run_path(str(DOC / "2026-12-18-fineweb-missed/availability.py"))
read, write = prior["read"], prior["write"]
POS = runpy.run_path(str(DOC / "2026-12-18-nemotron-simulation/simulate.py"))["POS"]


def classify(c, o, pos):
    w = c["word"]
    text = c["context"]
    spans = {m.span() for m in TOKEN.finditer(text) if m.group() == w}
    if not spans:
        raise ValueError("Missing exact normalized spelling")
    if o["alignment"] not in ("unique", "repeated_same_category"):
        return "unaligned"
    hits = json.loads(o["occurrences_json"])
    if not hits or {(h["start"], h["end"]) for h in hits} != spans:
        return "unaligned"
    if any(h["text"] != w or h["category"] != o["prediction"] for h in hits):
        raise ValueError("Inconsistent POS evidence")
    if POS.get(o["prediction"]) != pos:
        return "other_pos"
    return "compatible"


def audit(archive, work, out):
    targets = collector["targets"](archive)
    source = work / "source"
    manifest = json.loads((source / "manifest.json").read_text())
    original = archive / "fineweb-2026-10-26/source/concordances.csv"
    snippets = source / "concordances.csv"
    observations = work / "pos.csv"
    hashes = {
        original: "4bc58a2faa75d5be50fdd801676fcc22113a023e14162da241658216dfc34eb1",
        source / "sampling.csv": collector["SAMPLING"],
        snippets: manifest["artifacts"]["concordances.csv"],
        observations: _sha256(observations),
    }

    def verify():
        for path, h in hashes.items():
            if _sha256(path) != h:
                raise ValueError(f"Changed {path.name}")

    verify()
    saved = defaultdict(list)
    for c in read(original):
        if c["word"] in targets:
            saved[c["word"]].append(c)
    grouped = defaultdict(list)
    for i, (c, o) in enumerate(zip(read(snippets), read(observations), strict=True)):
        w = c["word"]
        if (str(i), w, c["sha256"]) != (o["context_id"], o["word"], o["document"]):
            raise ValueError("Changed POS order")
        grouped[w].append((c, classify(c, o, targets[w]["pos"])))
    with TemporaryDirectory(dir=out.parent) as tmp:
        missed = Path(tmp) / "missed.csv"
        prior["replay"](missed)
        needs = {r["word"]: int(r["needed"]) for r in read(missed)}
        rows = []
        for expected in read(prior["HERE"] / "counts.csv"):
            w = expected["word"]
            items = grouped[w]
            docs = [c["sha256"] for c, _ in items]
            hosts = [urlparse(c["url"]).hostname for c, _ in items]
            if (
                len(items) != int(expected["documents"])
                or len(set(docs)) != len(items)
                or not all(hosts)
                or len(set(hosts)) != int(expected["hosts"])
                or [c for c, _ in items[:2]] != saved[w]
                or docs[:2] != [targets[w]["doc1"], targets[w]["doc2"]]
                or any(status != "compatible" for _, status in items[:2])
            ):
                raise ValueError(f"Replay mismatch for {w}")
            counts = Counter(status for _, status in items[2:])
            good = [
                h
                for h, (_, status) in zip(hosts[2:], items[2:], strict=True)
                if status == "compatible"
            ]
            original_texts = {c["context"] for c, _ in items[:2]}
            distinct = {
                (host, c["context"])
                for (c, status), host in zip(items[2:], hosts[2:], strict=True)
                if status == "compatible"
                and host not in hosts[:2]
                and c["context"] not in original_texts
            }
            fresh = {text for _, text in distinct}
            # For a quota of two, two distinct endpoints on both sides suffice.
            capacity = min(2, len(fresh), len({host for host, _ in distinct}))
            rows.append(
                dict(
                    word=w,
                    pos=targets[w]["pos"],
                    extra_exact=len(items) - 2,
                    unaligned=counts["unaligned"],
                    other_pos=counts["other_pos"],
                    compatible=len(good),
                    compatible_hosts=len(set(good)),
                    new_hosts=len(set(good) - set(hosts[:2])),
                    distinct_texts=len(fresh),
                    capacity=capacity,
                    diverse_quota=int(capacity >= needs.get(w, 1)),
                    needed=needs.get(w, ""),
                )
            )
        stage = Path(tmp) / "results"
        stage.mkdir()
        write(stage / "forms.csv", rows)
        report = dict(
            sample_sha256=collector["SAMPLING"],
            concordances_sha256=hashes[snippets],
            pos_sha256=hashes[observations],
            unique_extra_documents=len(
                {c["sha256"] for items in grouped.values() for c, _ in items[2:]}
            ),
            totals={},
        )
        for name, group in [("all", rows), ("missed", [r for r in rows if r["needed"]])]:

            def quota(row):
                return row["needed"] if name == "missed" else 1

            report["totals"][name] = dict(
                forms=len(group),
                max_two_per_form=sum(r["capacity"] for r in group),
                diverse_forms=sum(r["capacity"] >= quota(r) for r in group),
                **{
                    k: sum(r[k] for r in group)
                    for k in ("extra_exact", "unaligned", "other_pos", "compatible")
                },
                **{
                    k + "_forms": sum(r[k] >= quota(r) for r in group)
                    for k in ("extra_exact", "compatible", "compatible_hosts", "new_hosts")
                },
            )
        (stage / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        verify()
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
