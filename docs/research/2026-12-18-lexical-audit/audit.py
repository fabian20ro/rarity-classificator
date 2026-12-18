"""Private, read-only lexical source audit. No inference or DB dependencies."""

from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.dataset import _game_key, _lexeme, _sha256
from classificator.evaluation.form_evidence_audit import SCOPE_FIELDS, _context
from classificator.evaluation.local_evidence import _loc, _Page, _text, source_senses_for

HERE = Path(__file__).resolve().parent
PILOT = HERE.parent / "2026-12-18-nemotron/probabilities.csv"
POS = {"noun": "N", "adjective": "A", "infinitive": "V", "finite_verb": "V"}


def read(path, delimiter=","):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream, delimiter=delimiter))


def pages(archive, reb):
    cache = reb / ".cache/dex_definitions"
    ledger = read(archive / "local-source-audit-2026-10-24/cache-ledger.csv")
    if {r["file"] for r in ledger} != {p.name for p in cache.glob("*.json")}:
        raise ValueError("Cache inventory changed")
    for r in ledger:
        path = cache / r["file"]
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != r["sha256"]:
            raise ValueError("Cache hash mismatch")
        item = json.loads(raw)
        if item["status"] == "ok" and item.get("html"):
            yield "cache", path.name, r["sha256"], item["original"], item["html"]
    for pack in ["review-remaining", "review-consolidated"]:
        directory = archive / "pilot-2026-10-17" / pack / "sources"
        for r in json.loads((directory / "manifest.json").read_text()):
            path = directory / (r["word"] + ".html")
            raw = path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != r["sha256"]:
                raise ValueError("Snapshot hash mismatch")
            yield pack, path.name, r["sha256"], r["word"], raw.decode()


# Prefilter individual HTML fragments. Only the full parser can qualify a sense.
HEADER = re.compile(r"<h[1-6]\b[^>]*\btree-heading\b[^>]*>(.*?)</h[1-6]>", re.S)
RAW = re.compile(r'<span class="def"[^>]*>\s*<b>(.*?)</b>', re.S)


def headings(html):
    for fragment in HEADER.findall(html):
        for node in _Page(fragment).root.nodes():
            if node.has("tree-pos-info"):
                yield _lexeme(_text(node.parent, ("tree-pos-info", "tree-inflected-form")))
    for fragment in RAW.findall(html):
        yield _lexeme(_text(_Page(fragment).root).split(",")[0].strip())


def witnesses(html, word, allowed):
    tree = defaultdict(list)
    for n in _Page(html).root.nodes():
        if n.has("meaningContainer"):
            tree[n.attrs.get("id", "")].append(
                sorted(
                    {
                        b.attrs["title"]
                        for b in n.nodes()
                        if b.has("badge-source") and b.attrs.get("title")
                    }
                )
            )
    senses = source_senses_for(html, word, [])
    parents = defaultdict(list)
    for s in senses:
        s.update(word_id=word, word=word, source_path="page", source_sha256="page")
        parents[tuple(s[k] for k in SCOPE_FIELDS) + (s["sense_id"],)].append(s)
    for s in senses:
        if _lexeme(s["heading"]) != word or not s["sense_id"]:
            continue
        status, _ = _context(s, parents)
        ident = s["sense_id"]
        refs = tree[ident]
        sources = (
            [s["source_dictionary"]]
            if s["source_dictionary"]
            else refs[0]
            if len(refs) == 1
            else []
        )
        if status == "usable_source_bounded":
            status = (
                "wrong_pos"
                if s["pos"] not in allowed
                else "supported"
                if sources
                else "missing_source"
            )
        yield dict(
            sense_id=ident,
            pos=s["pos"],
            detail=s["pos_detail"],
            status=status,
            dictionaries=json.dumps(sources, ensure_ascii=False),
            parent=s["parent_sense_id"],
            tags=s["tags"],
            number=s["number_restriction"],
            definition_sha256=hashlib.sha256(s["definition"].encode()).hexdigest(),
        )


def inspect(targets, archive, reb):
    index = defaultdict(set)
    ledger = []
    counts = Counter()
    for kind, name, digest, query, html in pages(archive, reb):
        counts[kind] += 1
        words = set(headings(html)) & targets.keys()
        if _lexeme(query) in targets:
            index[_lexeme(query)].add("query")
        for w in sorted(words):
            index[w].add("heading")
            for s in witnesses(html, w, targets[w]):
                ledger.append(dict(word=w, kind=kind, file=name, sha256=digest, query=query, **s))
    return index, ledger, counts


def export(path, rows):
    with path.open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(archive, reb, cohort, out):
    queue = archive / "screen-28145-2026-12-17/results/need-score.csv"
    locfile = archive / "independent-evidence-2026-10-30/inputs/loc.txt"
    tsv = sorted((reb / "build/experiment_reports").glob("dex*.tsv"))
    files = [
        PILOT,
        queue,
        locfile,
        archive / "local-source-audit-2026-10-24/cache-ledger.csv",
        *tsv,
    ]

    def hashes():
        return {p.name: _sha256(p) for p in files} | {
            k: _sha256(archive / "pilot-2026-10-17" / k / "sources/manifest.json")
            for k in ("review-remaining", "review-consolidated")
        }

    frozen = json.loads((HERE / "inputs.json").read_text())
    if hashes() != frozen:
        raise ValueError("Unexpected sources")
    loc = _loc(locfile)
    pilot = {r["word"] for r in read(PILOT) if r["defined"] == "0"}
    candidates = {r["word"]: r for r in read(queue) if r["dex"] != "usable"}
    if len(pilot) != 61 or len(candidates) != 8132 or pilot & candidates.keys():
        raise ValueError("Invalid cohorts")
    if cohort not in {"pilot", "candidates"}:
        raise ValueError("Invalid cohort")
    observed = {}
    if cohort == "candidates":
        for w, r in candidates.items():
            first, second = r["observations"].split("|")
            if (
                first != second
                or POS[first] not in loc[w]
                or loc[w] != set(r["loc_pos"].split("|"))
            ):
                raise ValueError("POS mismatch")
            observed[w] = POS[first]
    targets = {w: loc[w] for w in sorted(pilot if cohort == "pilot" else candidates)}
    index, ledger, counts = inspect(targets, archive, reb)
    reports = {_lexeme(r["original"]) for p in tsv for r in read(p, "\t")}
    found = defaultdict(set)
    origins = defaultdict(set)
    direct = set()
    same_key = set()
    meanings = {}
    for r in ledger:
        if r["status"] == "supported":
            found[r["word"]].add(r["pos"])
            origins[r["word"]].add(r["kind"])
            if _lexeme(r["query"]) == r["word"]:
                direct.add(r["word"])
            if _game_key(r["query"]) == _game_key(r["word"]):
                same_key.add(r["word"])
            key = (r["word"], r["pos"], r["sense_id"])
            if meanings.setdefault(key, r["definition_sha256"]) != r["definition_sha256"]:
                raise ValueError("Conflicting definition for same sense")
    rows = []
    for w, codes in targets.items():
        matched = found[w]
        rows.append(
            dict(
                word=w,
                loc="|".join(sorted(codes)),
                observed=observed.get(w, ""),
                exact_query=int("query" in index[w]),
                heading=int("heading" in index[w]),
                tsv=int(w in reports),
                covered="|".join(sorted(matched)),
                missing="|".join(sorted(codes - matched)),
                coverage="full" if matched == codes else "partial" if matched else "none",
            )
        )
    report = dict(
        forms=len(rows),
        pages=counts,
        coverage=Counter(r["coverage"] for r in rows),
        supported=sum(bool(r["covered"]) for r in rows),
        required_pairs=sum(map(len, targets.values())),
        supported_pairs=sum(map(len, found.values())),
        by_pos={
            c: dict(
                required=sum(c in v for v in targets.values()),
                matched=sum(c in v for v in found.values()),
            )
            for c in sorted(set.union(*targets.values()))
        },
        supported_via_cache=sum("cache" in v for v in origins.values()),
        supported_via_snapshots=sum(bool(v - {"cache"}) for v in origins.values()),
        observed_match=sum(c in found[w] for w, c in observed.items()) if observed else None,
        observed_by_pos={
            c: dict(
                required=list(observed.values()).count(c),
                matched=sum(c in found[w] for w, v in observed.items() if v == c),
            )
            for c in sorted(set(observed.values()))
        },
        query_supported=sum(r["exact_query"] and bool(r["covered"]) for r in rows),
        other_query_only=len(origins.keys() - direct),
        different_game_key_only=len(origins.keys() - same_key),
        unique_senses=len(meanings),
        status_counts=Counter(r["status"] for r in ledger),
        missing_observed_pos=[
            r["word"]
            for r in rows
            if r["observed"] and r["covered"] and r["observed"] not in r["covered"].split("|")
        ],
        wrong_pos_only=len(
            {r["word"] for r in ledger if r["status"] == "wrong_pos"} - origins.keys()
        ),
        **{k: sum(r[k] for r in rows) for k in ("exact_query", "heading", "tsv")},
    )
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "audit"
        stage.mkdir()
        for name, data in [("forms", rows), ("sources", ledger)]:
            p = stage / f"{name}.csv"
            export(p, data)
            report[name + "_sha256"] = _sha256(p)
        (stage / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        if hashes() != frozen:
            raise ValueError("Changed inputs")
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]))
