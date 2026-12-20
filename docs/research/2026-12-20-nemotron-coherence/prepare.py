"""Private full-inventory POS-only Score staging. No inference or writes to DB."""

from collections import Counter, defaultdict
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.audit_judge_evidence import POS
from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.dataset import _sha256

HERE = Path(__file__).resolve().parent
DOC = HERE.parent
strict = runpy.run_path(str(DOC / "2026-12-18-nemotron-strict/prepare.py"))
helpers = runpy.run_path(str(HERE / "coherence.py"))
checked, write = helpers["checked"], helpers["write"]
digest = strict["digest"]


def load(root):
    coverage = DOC / "2026-12-18-nemotron-coverage"
    inputs = json.loads((coverage / "inputs.json").read_text())
    folder = root / "nemotron-coverage-2026-12-18"
    forms = checked(
        folder / "results/inventory.csv",
        json.loads((coverage / "report.json").read_text())["inventory.csv"],
    )
    lex = checked(folder / "index/forms.csv", inputs["forms.csv"])
    candidates = checked(
        root / "conservative-export-2026-11-01/export/candidate.csv", inputs["candidate.csv"]
    )
    prior = checked(
        root / "nemotron-strict-2026-12-18/results/predictions.csv",
        json.loads((DOC / "2026-12-18-nemotron-strict-run/report.json").read_text())[
            "predictions.csv"
        ],
    )
    questions = json.loads((root / "nemotron-2026-12-18/records/118165.json").read_text())[
        "request"
    ]["questions"]
    if digest(questions) != strict["QUESTION"]:
        raise ValueError("Changed question")
    return forms, lex, candidates, prior, questions


def plan(forms, lex, candidates, prior, questions, *, resolve_loc=False):
    codes = {r["word"]: r["loc_detail"].split("|") for r in lex}
    members = defaultdict(dict)
    for r in candidates:
        members[r["word"]][r["word_id"]] = r
    if (
        len(members) != len(forms)
        or set(members) != set(codes)
        or len({r["word"] for r in forms}) != len(forms)
    ):
        raise ValueError("Incomplete inventory")
    cache = {r["control_request"]: r for r in prior if r["control_request"]}
    for row in forms:
        word = row["word"]
        ids = members[word]
        if set(row["word_ids"].split("|")) != ids.keys():
            raise ValueError("Changed inventory membership")
        if row["action"] == "protected" or any(
            r["decision_source"] != "baseline" for r in ids.values()
        ):
            yield "protected", None, ""
            continue
        if (
            resolve_loc
            and word == "mânca"
            and set(ids) == {"118802"}
            and ids["118802"]["type"] == "V"
            and codes[word] == ["T", "VT"]
        ):
            codes[word] = ["VT"]
        if set(codes[word]) - POS.keys():
            yield "hold_pos", None, ""
            continue
        evidence = dict(
            coverage="source_bounded_not_exhaustive",
            senses=[],
            valid_pos=sorted({POS[c] for c in codes[word]}),
        )
        state = dict(
            word=word,
            inventory_type=ids[min(ids, key=int)]["type"],
            form_contract=None,
            evidence=evidence,
        )
        q = strict["exp"]["variant"](
            dict(model=strict["exp"]["MODEL"], state=state, questions=questions), "pos"
        )
        hit = cache.get(digest(q))
        if hit and (hit["word"] != word or set(hit["word_ids"].split("|")) != ids.keys()):
            raise ValueError("Mismatched cache record")
        yield ("cached" if hit else "pending"), q, hit["control_record"] if hit else ""


def prepare(root, counter, vocab, out, *, resolve_loc=False):
    inputs = load(root)
    rows = []
    requests = []
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "stage"
        stage.mkdir()
        with (stage / "requests.jsonl").open("x") as stream:
            for form, (status, q, record) in zip(
                inputs[0], plan(*inputs, resolve_loc=resolve_loc), strict=True
            ):
                if status == "pending":
                    requests.append(q)
                    stream.write(json.dumps(q, sort_keys=True, ensure_ascii=False) + "\n")
                rows.append(
                    dict(
                        word=form["word"],
                        word_ids=form["word_ids"],
                        status=status,
                        request=digest(q) if q else "",
                        record=record,
                        line=len(requests) if status == "pending" else "",
                        tokens="",
                    )
                )
        counts = strict["tokens"](counter, vocab, requests)
        if max(counts) + 512 > 4096:
            raise ValueError("Context limit")
        for r in rows:
            if r["line"]:
                r["tokens"] = counts[r["line"] - 1]
        write(stage / "ledger.csv", rows)
        report = dict(
            forms=len(rows),
            ids=len(inputs[2]),
            status=Counter(r["status"] for r in rows),
            model=requests[0]["model"],
            question=digest(inputs[-1]),
            max_tokens=max(counts),
            reserve=512,
            sha256={k: _sha256(stage / k) for k in ("ledger.csv", "requests.jsonl")},
            upload_allowed=False,
        )
        (stage / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
