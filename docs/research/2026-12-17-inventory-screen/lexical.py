"""Private projection of usable POS labels only. No raw text exported."""

from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
from classificator.evaluation.combined_export import inventory_forms
from classificator.evaluation.dataset import _game_key, _lexeme, _read_csv
from classificator.evaluation.form_evidence_audit import SCOPE_FIELDS, _context
from classificator.evaluation.local_evidence import source_senses_for, _variants

SAMPLE = Path(__file__).resolve().parent.parent / "2026-12-17-combined-export/results/export.csv"


def project(word, cache):
    path = cache / (_game_key(word) + ".json")
    if not path.exists():
        return dict(status="absent", labels=[])
    raw = path.read_bytes()
    item = json.loads(raw)
    digest = hashlib.sha256(raw).hexdigest()
    if _lexeme(item["original"]) != word:
        return dict(status="other_spelling", labels=[], sha256=digest)
    if item["status"] != "ok" or not item.get("html"):
        return dict(status="unavailable", labels=[], sha256=digest)
    html = item["html"]
    senses = source_senses_for(html, word, list(_variants(html, word)))
    parents = defaultdict(list)
    for s in senses:
        s.update(word_id=word, word=word, source_path=path.name, source_sha256=digest)
        parents[tuple(s[k] for k in SCOPE_FIELDS) + (s["sense_id"],)].append(s)
    labels = sorted(
        {
            s["pos_detail"] or s["pos"]
            for s in senses
            if _context(s, parents)[0] == "usable_source_bounded"
        }
    )
    return dict(status="usable" if labels else "no_aligned_sense", labels=labels, sha256=digest)


def run(root, cache, output):
    _, forms = inventory_forms(
        root / "conservative-export-2026-11-01/export/candidate.csv",
        root / "fineweb-2026-10-26/source/frequencies.csv",
    )
    sample = {r["word"] for r in _read_csv(SAMPLE, {"word"})}
    data = {
        w: project(w, cache)
        for w, (source, base, n) in forms.items()
        if w not in sample and source == "baseline" and (base != 4 or n >= 2)
    }
    with output.open("x") as stream:
        json.dump(data, stream, ensure_ascii=False, sort_keys=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
