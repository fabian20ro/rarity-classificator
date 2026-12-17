"""Offline diagnostic for Romanian feminine singular ă → a."""

from collections import defaultdict
import json

from .dataset import _lexeme, _read_csv, _vocabulary
from .judge_comparison import _indexed


def compare(forms, contexts, vocabulary):
    targets = _indexed(forms, {"word", "cohort", "delta", "flag", "pos_conflicts"})
    nouns = {_lexeme(r["word"]) for r in _vocabulary(vocabulary) if r["type"] == "N"}
    seen = set()
    groups = defaultdict(list)
    for c in _read_csv(contexts, {"context_id", "word_id", "word", "conflict", "lemmas"}):
        cid = c["context_id"]
        if (
            not cid
            or cid in seen
            or targets.get(c["word_id"], {}).get("word") != c["word"]
            or c["conflict"] not in {"0", "1"}
        ):
            raise ValueError("Invalid context identity")
        lemmas = json.loads(c["lemmas"])
        if not isinstance(lemmas, list) or any(
            not isinstance(v, str) or not v.strip() for v in lemmas
        ):
            raise ValueError("Invalid lemma list")
        c["lemmas"] = set(lemmas)
        seen.add(cid)
        groups[c["word_id"]].append(c)
    rows = []
    for wid, r in targets.items():
        word = r["word"]
        pair = groups[wid]
        if (
            len(pair) != 2
            or sum(int(c["conflict"]) for c in pair) != int(r["pos_conflicts"])
            or r["flag"] not in {"0", "1"}
            or r["cohort"] not in {"150", "50", "unlabelled"}
            or (r["cohort"] == "unlabelled") != (r["delta"] == "")
        ):
            raise ValueError("Inconsistent inputs")
        lemma = word[:-1] + "ă"
        supported = (
            word.endswith("a")
            and lemma in nouns
            and all(c["conflict"] == "1" and c["lemmas"] == {lemma} for c in pair)
        )
        status = (
            "supported"
            if supported
            else "unresolved"
            if any(c["lemmas"] for c in pair)
            else "no_candidate"
        )
        rows.append(
            dict(
                **r,
                status=status,
                noun_lemma=lemma if supported else "",
                remaining=int(r["flag"] == "1" and not supported),
            )
        )
    report = {}
    for cohort in ("150", "50", "unlabelled"):
        group = [r for r in rows if r["cohort"] == cohort]
        report[cohort] = dict(n=len(group))
        for name, key in (("before", "flag"), ("after", "remaining")):
            selected = [r for r in group if int(r[key])]
            stats = dict(flagged=len(selected))
            if cohort != "unlabelled":
                stats.update(
                    within_one=sum(abs(int(r["delta"])) <= 1 for r in selected),
                    detected=sum(int(r["delta"]) <= -2 for r in selected),
                )
            report[cohort][name] = stats
    return rows, report


def definite_lemmas(word, observed, tokens):
    required = dict(Definite="Def", Gender="Fem", Number="Sing")
    lemmas = []
    if observed == "noun" and all(
        t["text"] == word and t["category"] == "noun" and required.items() <= t["morph"].items()
        for t in tokens
    ):
        lemmas = sorted({_lexeme(t["lemma"]) for t in tokens})
    return lemmas


def project_contexts(path, ids):
    fields = {
        "word_id",
        "word",
        "context_id",
        "category_compatibility",
        "observed_pos",
        "occurrences_json",
    }
    rows = []
    for c in _read_csv(path, fields):
        if c["word_id"] not in ids:
            continue
        tokens = json.loads(c["occurrences_json"])
        conflict = c["category_compatibility"] == "incompatible"
        lemmas = definite_lemmas(c["word"], c["observed_pos"], tokens) if conflict else []
        rows.append(
            dict(
                word_id=c["word_id"],
                word=c["word"],
                context_id=c["context_id"],
                conflict=int(conflict),
                lemmas=json.dumps(lemmas, ensure_ascii=False),
            )
        )
    return rows
