"""Exact headword dictionary index, offline only."""

from collections import defaultdict
import hashlib
import json
import re
from tempfile import TemporaryDirectory
from pathlib import Path
from .dataset import _lexeme, _write_csv
from .form_evidence_audit import SCOPE_FIELDS, _context
from .local_evidence import _Page, _text, source_senses_for
from .d1_publication import _rename_exclusive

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
        status, context = _context(s, parents)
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
            definition=s["definition"],
            context=context,
            heading=s["heading"],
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


KEY = ["word", "pos", "sense_id"]
CONTENT = [
    "heading",
    "detail",
    "definition",
    "context",
    "definition_sha256",
    "parent",
    "tags",
    "number",
]
ORIGIN = ["kind", "file", "sha256", "query", "dictionaries"]


def scan_pages(targets, pages):
    for kind, name, digest, query, html in pages:
        for word in sorted(set(headings(html)) & targets.keys()):
            for s in witnesses(html, word, targets[word]):
                yield dict(word=word, kind=kind, file=name, sha256=digest, query=query, **s)


def export_index(targets, pages, output, *, observed=None, raw_pos=None):
    return index_records(
        targets, scan_pages(targets, pages), output, observed=observed, raw_pos=raw_pos
    )


def index_records(targets, records, output, *, observed=None, raw_pos=None):
    if observed is not None and (observed.keys() != targets.keys() or not all(observed.values())):
        raise ValueError("Incomplete observation grid")
    grouped = defaultdict(list)
    excluded = []
    for row in records:
        if row["status"] != "supported":
            excluded.append(row)
            continue
        if (
            row["pos"] not in targets.get(row["word"], set())
            or _lexeme(row["heading"]) != row["word"]
            or not row["sense_id"]
            or not row["definition"].strip()
            or hashlib.sha256(row["definition"].encode()).hexdigest() != row["definition_sha256"]
            or not re.fullmatch("[0-9a-f]{64}", row["sha256"])
            or not json.loads(row["dictionaries"])
        ):
            raise ValueError("Invalid lexical witness")
        grouped[tuple(row[k] for k in KEY)].append(row)
    senses = []
    sources = []
    valid = {}
    for key, group in sorted(grouped.items()):
        if len({tuple(row[k] for k in CONTENT) for row in group}) > 1:
            excluded.extend(dict(row, status="conflict") for row in group)
            continue
        valid[key] = group
    for key, group in valid.items():
        seen = {key}
        parent = group[0]["parent"]
        while parent:
            parent_key = (*key[:2], parent)
            if parent_key in seen or parent_key not in valid:
                excluded.extend(dict(row, status="missing_parent") for row in group)
                break
            seen.add(parent_key)
            parent = valid[parent_key][0]["parent"]
        if parent:
            continue
        senses.append(group[0])
        sources.extend(group)
    covered = defaultdict(set)
    matches = set()
    for row in senses:
        word = row["word"]
        covered[word].add(row["pos"])
        row["gender_check"] = ""
        if raw_pos is not None and row["pos"] == "N":
            labels = set(row["detail"].split())
            genders = {
                c
                for name, c in [("masculin", "M"), ("feminin", "F"), ("neutru", "N")]
                if name in labels
            }
            allowed = raw_pos[word]
            if "MF" in allowed:
                allowed = allowed | {"M", "F"}
            row["gender_check"] = (
                "unknown" if not genders else "match" if genders & allowed else "mismatch"
            )
            if row["gender_check"] == "match":
                matches.add(word)
    forms = []
    for word, codes in sorted(targets.items()):
        found = covered[word]
        pos = (observed or {}).get(word, "")
        status = (
            "no_sense" if not found else "other_pos" if pos and pos not in found else "supported"
        )
        forms.append(
            dict(
                word=word,
                loc="|".join(sorted(codes)),
                observed=pos,
                loc_detail="|".join(sorted(raw_pos[word])) if raw_pos else "",
                gender_match=int(word in matches)
                if raw_pos and pos == "N" and "N" in found
                else "",
                covered="|".join(sorted(found)),
                missing="|".join(sorted(codes - found)),
                status=status,
            )
        )
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "index"
        stage.mkdir()
        _write_csv(stage / "forms.csv", list(forms[0]), forms)
        _write_csv(stage / "senses.csv", KEY + CONTENT + ["gender_check"], senses)
        _write_csv(stage / "sources.csv", KEY + ORIGIN, sources)
        _write_csv(stage / "excluded.csv", KEY + CONTENT + ORIGIN + ["status"], excluded)
        _rename_exclusive(stage, output)
