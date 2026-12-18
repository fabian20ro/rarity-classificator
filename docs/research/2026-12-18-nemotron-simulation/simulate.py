"""Private offline comparison. Distance from baseline is not prediction error."""

from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from classificator.evaluation.dataset import _lexeme, _sha256, _write_csv
from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.occurrence_evidence import _quality, _window

HERE = Path(__file__).resolve().parent
DOC = HERE.parent
runner = runpy.run_path(str(DOC / "2026-12-18-nemotron-strict-run/run.py"))
POS = {"noun": "N", "adjective": "A", "infinitive": "V", "finite_verb": "V"}


def read(path):
    with path.open(newline="") as stream:
        yield from csv.DictReader(stream)


def simulate(base, defined, control):
    if (
        base != 4
        or defined not in range(1, 6)
        or (defined == 3) != (control is not None)
        or (control is not None and control not in range(1, 6))
    ):
        raise ValueError("Invalid fallback or conditional control")
    return 4 if control == 4 else defined


def documents(pair, word, pos):
    if (
        len(pair) != 2
        or len({o["document"] for o, c in pair}) != 2
        or len({o["prediction"] for o, c in pair}) != 1
    ):
        raise ValueError("Need distinct documents and consistent category")
    hosts = set()
    flags = []
    lemmas = []
    for o, c in pair:
        text = c["context"]
        hits = json.loads(o["occurrences_json"])
        if (
            not hits
            or not o["document"]
            or c["sha256"] != o["document"]
            or c["word"] != word
            or o["word"] != word
            or POS.get(o["prediction"]) != pos
            or o["alignment"] not in ("unique", "repeated_same_category")
        ):
            raise ValueError("Document or POS mismatch")
        hosts.add(urlsplit(c["url"]).hostname)
        issues = set()
        for hit in hits:
            a, b = hit["start"], hit["end"]
            if (
                not 0 <= a < b <= len(text)
                or _lexeme(text[a:b]) != word
                or _lexeme(hit["text"]) != word
                or hit["category"] != o["prediction"]
            ):
                raise ValueError("Wrong exact span")
            left, right = _window(text, a, b)
            issues.update(_quality(text, a, b, text[left:right]))
        flags.append("|".join(sorted(issues)))
        lemmas.append(any(_lexeme(h["lemma"]) == word for h in hits))
    return dict(
        doc1=pair[0][0]["document"],
        doc2=pair[1][0]["document"],
        two_hosts=int(len(hosts) == 2 and None not in hosts),
        flags1=flags[0],
        flags2=flags[1],
        clear_windows=int(not any(flags)),
        lemma_docs=sum(lemmas),
    )


def lexical(senses, links, pos):
    if len(senses) != len(links) or not any(r["pos"] == pos for r in links):
        raise ValueError("Missing linked senses")
    active = []
    for i, (s, r) in enumerate(zip(senses, links, strict=True), 1):
        if int(r["position"]) != i or not json.loads(r["sources"]):
            raise ValueError("Invalid provenance")
        if r["pos"] == pos:
            active.append(s)
    marked = sum(
        any(
            {"rar", "regional", "învechit"} & set(label.casefold().split())
            for label in s["usage_labels"]
        )
        for s in active
    )
    return dict(
        pos_senses=len(active),
        marked_only=int(marked == len(active)),
        number_limited=sum(bool(s["number_restriction"]) for s in active),
        unmarked=sum(not s["usage_labels"] and not s["number_restriction"] for s in active),
    )


def audit(root):
    strict = root / "nemotron-strict-2026-12-18"
    folder = strict / "final"
    predictions = strict / "results/predictions.csv"
    inventory = root / "conservative-export-2026-11-01/export/candidate.csv"
    signals = root / "nemotron-coverage-2026-12-18/results/missing.csv"
    observations = root / "screen-28145-2026-12-17/pos.csv"
    contexts = root / "fineweb-2026-10-26/source/concordances.csv"
    links = folder / "links.csv"
    screen = json.loads((DOC / "2026-12-17-inventory-screen/sources.json").read_text())

    def report(name):
        return json.loads((DOC / ("2026-12-18-nemotron-" + name) / "report.json").read_text())

    hashes = {
        predictions: report("strict-run")["predictions.csv"],
        links: report("strict")["sha256"]["links.csv"],
        signals: report("coverage")["missing.csv"],
        observations: screen["pos.csv"],
        inventory: screen["candidate.csv"],
        contexts: "4bc58a2faa75d5be50fdd801676fcc22113a023e14162da241658216dfc34eb1",
    }

    def check():
        for path, h in hashes.items():
            if _sha256(path) != h:
                raise ValueError(f"Changed input {path.name}")

    check()
    grid = runner["load_grid"](folder)
    saved = runner["replay"](folder, strict / "campaign", grid)
    ids = {r["word_id"]: r for r in read(inventory)}
    signal = {r["word"]: r for r in read(signals) if r["queue"] == "eligible"}
    sources = defaultdict(list)
    for r in read(links):
        if not r["excluded"]:
            sources[r["word"]].append(r)
    docs = defaultdict(list)
    for i, (o, c) in enumerate(zip(read(observations), read(contexts), strict=True)):
        if int(o["context_id"]) != i:
            raise ValueError("Changed context order")
        if o["word"] in signal:
            docs[o["word"]].append((o, c))
    rows = []
    for p, r, q in zip(read(predictions), saved, grid, strict=True):
        w = p["word"]
        members = p["word_ids"].split("|")
        feature = signal[w]
        if (
            any(p[k] != str(v) for k, v in r.items())
            or feature["signal"] != "absent"
            or feature["exact_frequency"]
            or set(members) != set(feature["word_ids"].split("|"))
            or any(
                ids[k]["word"] != w
                or ids[k]["decision_source"] != "baseline"
                or ids[k]["baseline_level"] != "4"
                for k in members
            )
        ):
            raise ValueError("Wrong population")
        base = int(ids[members[0]]["baseline_level"])
        guarded = simulate(base, r["defined"], r["control"] or None)
        senses = runner["request"](folder, q, "defined")["state"]["evidence"]["senses"]
        rows.append(
            dict(
                **r,
                word_ids=p["word_ids"],
                pos=p["observed"],
                baseline=base,
                guarded=guarded,
                jump=int(abs(base - guarded) >= 2),
                competitor=int(bool(int(feature["inventory_alt"]) or int(feature["wordfreq_alt"]))),
                **documents(docs[w], w, p["observed"]),
                **lexical(senses, sources[w], p["observed"]),
            )
        )
    check()
    return rows


def summary(rows):
    return dict(
        forms=len(rows),
        ids=sum(len(r["word_ids"].split("|")) for r in rows),
        **{
            k: Counter(r[k] for r in rows)
            for k in ("baseline", "defined", "guarded", "pos", "lemma_docs")
        },
        **{
            k: sum(r[k] for r in rows)
            for k in ("trigger", "jump", "competitor", "two_hosts", "clear_windows", "marked_only")
        },
        number_limited=sum(bool(r["number_limited"]) for r in rows),
        no_unmarked=sum(not r["unmarked"] for r in rows),
        review_flags=sum(bool(reasons(r)) for r in rows),
    )


def reasons(r):
    return "|".join(
        k
        for k, v in dict(
            spelling=r["competitor"],
            window=not r["clear_windows"],
            same_host=not r["two_hosts"],
            lemma=r["lemma_docs"] < 2,
            marked=r["marked_only"],
            number=r["number_limited"],
        ).items()
        if v
    )


def run(root, out):
    rows = audit(root)
    for r in rows:
        r["flags"] = reasons(r)
    groups = {
        "all": rows,
        "large": [r for r in rows if r["jump"]],
        "triggers": [r for r in rows if r["trigger"]],
        "one": [r for r in rows if r["defined"] == 1],
        "two": [r for r in rows if r["defined"] == 2],
    }
    report = {k: summary(v) for k, v in groups.items()}
    report["upload_allowed"] = False
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "report"
        stage.mkdir()
        for name in ("all", "large", "triggers"):
            path = stage / (name + ".csv")
            _write_csv(path, list(rows[0]), groups[name])
            report[path.name] = _sha256(path)
        (stage / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
