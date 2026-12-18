"""Offline context, case and combined screening diagnostics."""

import re
from collections import Counter, defaultdict
from .dataset import _lexeme, _read_csv
from .judge_comparison import _indexed
from . import d1_reporting as reporting


def context_signals(word, text, entities):
    name = period = expansion = False
    for m in re.finditer(r"(?<!\w)" + re.escape(word) + r"(?!\w)", text):
        name |= any(
            start < m.end() and end > m.start() and label in {"PERSON", "ORGANIZATION"}
            for start, end, label in entities
        )
        if 2 <= len(word) <= 5:
            tail = text[m.end() :]
            period |= tail.startswith(".")
            match = re.match(r"\s*\(([^()]+)\)", tail)
            if match:
                parts = re.findall(r"[^\W\d_]+", match[1])
                expansion |= "".join(p[0] for p in parts) == word
    return name, period, expansion


def case_signals(lines, words):
    totals = Counter()
    initial = Counter()
    upper = Counter()
    for line in lines:
        token, count = line.rstrip("\r\n").rsplit("\t", 1)
        word = _lexeme(token)
        if word in words:
            n = int(count)
            totals[word] += n
            initial[word] += n * token[0].isupper()
            upper[word] += n * token.isupper()
    result = {}
    for word in words:
        if totals[word] < 10:
            tag = "insufficient"
        elif 2 <= len(word) <= 5 and upper[word] * 5 >= totals[word] * 4:
            tag = "acronym"
        elif initial[word] * 5 >= totals[word] * 4:
            tag = "capitalized"
        else:
            tag = "ordinary"
        result[word] = tag
    return result


def detect(forms, contexts, cases):
    targets = _indexed(forms, {"word", "cohort", "remaining", "delta"})
    seen = set()
    groups = defaultdict(list)
    for c in _read_csv(
        contexts,
        {"context_id", "word_id", "word", "document_sha256", "name", "period", "expansion"},
    ):
        cid = c["context_id"]
        if (
            not cid
            or cid in seen
            or targets.get(c["word_id"], {}).get("word") != c["word"]
            or not re.fullmatch("[a-f0-9]{64}", c["document_sha256"])
            or any(c[k] not in {"0", "1"} for k in ("name", "period", "expansion"))
        ):
            raise ValueError("Invalid context")
        seen.add(cid)
        groups[c["word_id"]].append(c)
    rows = {}
    for wid, r in targets.items():
        pair = groups[wid]
        if (
            len(pair) != 2
            or len({c["document_sha256"] for c in pair}) != 2
            or r["remaining"] not in {"0", "1"}
            or cases.get(r["word"]) not in {"capitalized", "acronym", "ordinary", "insufficient"}
        ):
            raise ValueError("Invalid evidence")
        name = all(c["name"] == "1" for c in pair)
        abbr = all(c["period"] == "1" for c in pair) or any(c["expansion"] == "1" for c in pair)
        case = cases[r["word"]] in {"capitalized", "acronym"}
        spelling = int(r["remaining"])
        combined = spelling or name or abbr
        rows[wid] = dict(
            word_id=wid,
            word=r["word"],
            cohort=r["cohort"],
            spelling=spelling,
            name=int(name),
            abbreviation=int(abbr),
            combined=int(combined),
            case=int(case),
            with_case=int(combined or case),
        )
    return rows


SIGNALS = ("spelling", "name", "abbreviation", "combined", "case", "with_case")


def simulate(source, flags):
    saved = _indexed(source, {"word", "cohort", "wordfreq", "human_level", "baseline", "relaxed"})
    observed = {k for k, r in saved.items() if float(r["wordfreq"] or 0)}
    if (
        observed != {k for k, r in flags.items() if r["cohort"] != "unlabelled"}
        or (flags.keys() - observed) & saved.keys()
    ):
        raise ValueError("Mismatched frequency cohort")
    rows = []
    for wid, r in saved.items():
        relaxed = int(r["relaxed"])
        if (
            r["cohort"] not in {"150", "50"}
            or r["human_level"] not in set("12345")
            or not 0 <= float(r["wordfreq"] or 0) <= 1
            or (
                wid in observed
                and (
                    any(flags[wid][k] != r[k] for k in ("word", "cohort"))
                    or r["baseline"] not in set("123")
                    or int(r["baseline"]) != relaxed
                )
            )
            or (wid not in observed and (r["baseline"] != "4" or relaxed not in (3, 4)))
        ):
            raise ValueError("Invalid frozen score")
        moves = {m: relaxed + (flags[wid][m] if wid in observed else 0) for m in SIGNALS}
        rows.append(
            dict(
                word_id=wid,
                word=r["word"],
                cohort=r["cohort"],
                human_level=int(r["human_level"]),
                baseline=int(r["baseline"]),
                relaxed=relaxed,
                **moves,
            )
        )
    report = {}
    for cohort in ("150", "50"):
        group = [r for r in rows if r["cohort"] == cohort]
        metrics = reporting.metrics(
            {"all": group, "true5": [r for r in group if r["human_level"] == 5]},
            ["baseline", "relaxed", *SIGNALS],
        )
        report[cohort] = {}
        for m, subsets in metrics.items():
            summary = {
                k: {field: v[field] for field in ("n", "severe", "excess_error_total", "exact")}
                for k, v in subsets.items()
            }
            for control in ("baseline", "relaxed"):
                summary["vs_" + control] = reporting.paired({"all": group}, m, control)["all"]
            if m in SIGNALS:
                gaps = [r["human_level"] - r["baseline"] for r in group if r[m] != r["relaxed"]]
                summary.update(
                    flags=len(gaps),
                    detected=sum(d >= 2 for d in gaps),
                    within_one_flags=sum(abs(d) <= 1 for d in gaps),
                    opposite_flags=sum(d <= -2 for d in gaps),
                )
            report[cohort][m] = summary
    extra = [r for r in flags.values() if r["cohort"] == "unlabelled"]
    report["unlabelled"] = dict(n=len(extra), **{m: sum(r[m] for r in extra) for m in SIGNALS})
    return rows, report
