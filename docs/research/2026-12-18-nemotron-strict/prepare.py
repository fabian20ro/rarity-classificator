"""Private, offline native Score queue. No model execution."""

from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.local_evidence import _number_restriction
from classificator.evaluation.audit_judge_evidence import GRAMMAR, POS
from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.dataset import _sha256, _write_csv

HERE = Path(__file__).resolve().parent
DOC = HERE.parent
exp = runpy.run_path(str(DOC / "2026-12-18-nemotron-diacritics/experiment.py"))
digest = exp["digest"]
QUESTION = "cd4b1311516879daa3eba95d408fb3dc7004f85103b48ae839a6220df9ae3f1f"


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def key(row):
    return row["word"], row["pos"], row["sense_id"]


def project(row, senses, codes):
    parents = []
    seen = set()
    current = row
    while True:
        if key(current) in seen:
            raise ValueError("Parent cycle")
        seen.add(key(current))
        if current["pos"] == "N" and current["gender_check"] != "match":
            return None, "gender"
        tags = json.loads(current["tags"])
        if current["number"]:
            tags = [
                tag for tag in tags if _number_restriction([tag]) in (None, "", current["number"])
            ]
        grammar = {g.lower() for t in tags for g in GRAMMAR.findall(t)}
        if (
            current["pos"] == "V"
            and "VT" in codes
            and "V" not in codes
            and "intranzitiv" in grammar
            and "tranzitiv" not in grammar
        ):
            return None, "transitivity"
        if current is row:
            item = dict(
                pos=row["detail"],
                definition=row["definition"],
                context=parents,
                context_incomplete=False,
                number_restriction=row["number"],
                grammar=sorted(grammar),
                usage_labels=sorted(set(tags)),
            )
        else:
            parents.insert(0, current["definition"])
        if not current["parent"]:
            return item, ""
        current = senses[row["word"], row["pos"], current["parent"]]


def tokens(counter, vocab, requests):
    text = "".join(json.dumps(q, ensure_ascii=False, sort_keys=True) + "\n" for q in requests)
    result = subprocess.run(
        [counter, vocab], input=text.encode("utf-8"), capture_output=True, check=True
    )
    counts = list(map(int, result.stdout.splitlines()))
    if len(counts) != len(requests) or min(counts) <= 0:
        raise ValueError("Tokenizer count mismatch")
    return counts


def calibrate(root, counter, vocab):
    archived = [
        json.loads(path.read_text())
        for folder in [
            "nemotron-2026-12-18",
            "nemotron-2026-12-18-diacritics",
            "nemotron-pairs-2026-12-18",
        ]
        for path in sorted((root / folder / "records").glob("*.json"))
    ]
    if len(archived) != 692:
        raise ValueError("Unexpected history")
    counts = tokens(counter, vocab, [a["request"] for a in archived])
    offsets = [a["response"]["usage"]["input_tokens"] - n for a, n in zip(archived, counts)]
    if max(offsets) > 512:
        raise ValueError("Revisit token allowance")
    return dict(
        records=len(offsets), min_offset=min(offsets), max_offset=max(offsets), allowance=512
    )


def prepare(root, counter, vocab, out):
    index = root / "lexical-index-2026-12-18/index-final"
    queue = index / "queue"
    manifest = json.loads((DOC / "2026-12-18-lexical-index/report.json").read_text())
    coverage = DOC / "2026-12-18-nemotron-coverage"
    expected = json.loads((coverage / "report.json").read_text())
    missing = root / "nemotron-coverage-2026-12-18/results/missing.csv"
    inventory = root / "conservative-export-2026-11-01/export/candidate.csv"
    decisions = index / "decisions.csv"
    files = {
        missing: expected["missing.csv"],
        inventory: json.loads((coverage / "inputs.json").read_text())["candidate.csv"],
        decisions: manifest["decisions_sha256"],
        **{queue / k: v for k, v in manifest["queue"]["sha256"].items()},
    }

    def check():
        if any(_sha256(p) != h for p, h in files.items()):
            raise ValueError("Changed queue inputs")

    check()
    target = {r["word"]: r for r in read(missing) if r["queue"] == "eligible"}
    forms = {
        r["word"]: r
        for r in read(decisions)
        if r["reason"] == "accepted" and r["gender_match"] != "0"
    }
    if forms.keys() != target.keys() or len(forms) != 1770:
        raise ValueError("Strict grid mismatch")
    ids = {r["word_id"]: r for r in read(inventory)}
    template = json.loads((root / "nemotron-2026-12-18/records/118165.json").read_text())["request"]
    if digest(template["questions"]) != QUESTION:
        raise ValueError("Changed question")
    sources = defaultdict(list)
    for r in read(queue / "sources.csv"):
        sources[key(r)].append(r)
    byword = defaultdict(list)
    senses = {}
    for s in read(queue / "senses.csv"):
        if key(s) in senses or not sources[key(s)]:
            raise ValueError("Invalid provenance")
        senses[key(s)] = s
        byword[s["word"]].append(s)
    rows = []
    links = []
    requests = []
    for word, r in sorted(forms.items()):
        members = r["word_ids"].split("|")
        if set(members) != set(target[word]["word_ids"].split("|")) or any(
            ids[i]["word"] != word or ids[i]["decision_source"] != "baseline" for i in members
        ):
            raise ValueError("Inventory mismatch")
        wid = min(members, key=int)
        codes = set(r["loc_detail"].split("|"))
        items = []
        covered = set()
        for s in byword[word]:
            item, reason = project(s, senses, codes)
            if item:
                items.append(item)
                covered.add(s["pos"])
            links.append(
                dict(
                    word_id=wid,
                    word=word,
                    pos=s["pos"],
                    sense_id=s["sense_id"],
                    position=len(items) if item else "",
                    excluded=reason,
                    sources=json.dumps(sources[key(s)], ensure_ascii=False, sort_keys=True),
                )
            )
        gap = set(r["loc"].split("|")) - covered
        evidence = dict(
            coverage="source_bounded_not_exhaustive",
            valid_pos=sorted({POS[c] for c in codes} | {s["pos"] for s in items}),
            senses=items,
        )
        q = dict(
            model=exp["MODEL"],
            questions=template["questions"],
            state=dict(
                word=word, inventory_type=ids[wid]["type"], form_contract=None, evidence=evidence
            ),
        )
        defined = exp["variant"](q, "original")
        control = exp["variant"](q, "pos")
        requests.extend([defined, control])
        rows.append(
            dict(
                word_id=wid,
                word=word,
                word_ids=r["word_ids"],
                observed=r["observed"],
                missing_pos="|".join(sorted(gap)),
                senses=len(items),
                status="hold_observed"
                if r["observed"] in gap
                else "hold_partial"
                if gap
                else "candidate",
                defined=digest(defined),
                control=digest(control),
            )
        )
    calibration = calibrate(root, counter, vocab)
    counts = tokens(counter, vocab, requests)
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "inputs"
        stage.mkdir()
        for arm in ("defined", "control"):
            (stage / arm).mkdir()
        for i, row in enumerate(rows):
            for j, arm in enumerate(("defined", "control")):
                k = 2 * i + j
                row[arm + "_tokens"] = counts[k]
                if counts[k] + 512 > 8192:
                    row["status"] = "hold_size"
                if row["senses"] or arm == "control":
                    (stage / arm / (row["word_id"] + ".json")).write_text(
                        json.dumps(requests[k], ensure_ascii=False, sort_keys=True)
                    )
            if row["status"] == "candidate":
                row["status"] = "ready"
        ready = [r for r in rows if r["status"] == "ready"]
        for name, data in [("forms", rows), ("first", ready), ("links", links)]:
            _write_csv(stage / (name + ".csv"), list(data[0]), data)
        report = dict(
            forms=len(rows),
            ids=sum(len(r["word_ids"].split("|")) for r in rows),
            statuses=Counter(r["status"] for r in rows),
            sense_status=Counter(r["excluded"] or "included" for r in links),
            calibration=calibration,
            question_sha256=QUESTION,
            max_defined=max(counts[::2]),
            max_control=max(counts[1::2]),
            above_4096=sum(t + 512 > 4096 for t in counts[::2]),
            sha256={p.name: _sha256(p) for p in stage.glob("*.csv")},
        )
        (stage / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        check()
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
