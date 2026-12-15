"""Offline screening only. No prediction changes."""

from collections import defaultdict

from .dataset import _read_csv, _game_key, _lexeme
from .judge_comparison import _indexed


def spelling_counts(source, inventory, wordfreq):
    words = _indexed(source, {"word"})
    keys = {_game_key(r["word"]) for r in words.values()}

    def index(forms):
        grouped = defaultdict(set)
        for word in forms:
            key = _game_key(word)
            if key in keys:
                grouped[key].add(_lexeme(word))
        return grouped

    def count(word, grouped):
        marks = {"a": "ăâ", "i": "î", "s": "ș", "t": "ț"}
        return sum(
            other != word
            and len(other) == len(word)
            and all(a == b or b in marks.get(a, "") for a, b in zip(word, other))
            for other in grouped[_game_key(word)]
        )

    sources = index(inventory), index(wordfreq)
    return {k: tuple(count(_lexeme(r["word"]), g) for g in sources) for k, r in words.items()}


def _contexts(path, labels, saved, parent=None):
    rows = {}
    for c in _read_csv(
        path,
        {"word_id", "context_id", "word", "cohort", *labels}
        | ({"pair_calls"} if parent is not None else set()),
    ):
        cid, wid = c["context_id"], c["word_id"]
        if (
            not cid
            or cid in rows
            or wid not in saved
            or any(c[k] != saved[wid][k] for k in ("word", "cohort"))
            or any(c[k] not in {"compatible", "incompatible", "unclear"} for k in labels)
            or (
                parent is not None
                and (parent.get(cid, {}).get("word_id") != wid or not c["pair_calls"].isdecimal())
            )
        ):
            raise ValueError("Invalid context or prediction")
        rows[cid] = c
    return rows


def screen(source, alternatives, pos, pairs):
    saved = _indexed(source, {"word", "wordfreq", "baseline", "human_level", "cohort"})
    variants = _indexed(alternatives, {"word", "inventory", "wordfreq"})
    if saved.keys() != variants.keys() or any(
        v["word"] != saved[k]["word"]
        or not all(v[f].isdecimal() for f in ("wordfreq", "inventory"))
        for k, v in variants.items()
    ):
        raise ValueError("Invalid spelling counts")
    contexts = _contexts(pos, ("category_compatibility", "sense_prediction"), saved)
    predictions = _contexts(pairs, ("d1_sense", "luna_sense"), saved, contexts)
    calls = {k: c for k, c in predictions.items() if int(c["pair_calls"]) > 0}
    groups = defaultdict(list)
    for c in contexts.values():
        groups[c["word_id"]].append(c)
    rows = []
    for wid, r in saved.items():
        frequency = float(r["wordfreq"] or 0)
        if (
            not 0 <= frequency <= 1
            or r["cohort"] not in {"150", "50"}
            or any(r[k] not in set("12345") for k in ("baseline", "human_level"))
            or len(groups[wid]) > 2
        ):
            raise ValueError("Invalid frozen input")
        if not frequency:
            continue
        alt = variants[wid]
        group = groups[wid]
        paired = [calls[c["context_id"]] for c in group if c["context_id"] in calls]

        def conflicts(items, key):
            return sum(c[key] == "incompatible" for c in items)

        inventory = int(alt["inventory"]) > 0
        frequency = int(alt["wordfreq"]) > 0
        spelling = inventory or frequency
        p = conflicts(group, "category_compatibility")
        s = conflicts(group, "sense_prediction")
        flags = dict(
            inventory_alt=inventory,
            wordfreq_alt=frequency,
            spelling=spelling,
            pos=p == 2,
            sense=s == 2,
            d1_pair=conflicts(paired, "d1_sense") == 2,
            luna_pair=conflicts(paired, "luna_sense") == 2,
            union=spelling or p == 2 or s == 2,
            narrow=spelling and (p > 0 or s > 0),
        )
        rows.append(
            dict(
                word_id=wid,
                word=r["word"],
                cohort=r["cohort"],
                contexts=len(group),
                pair_contexts=len(paired),
                pos_unclear=sum(c["category_compatibility"] == "unclear" for c in group),
                sense_unclear=sum(c["sense_prediction"] == "unclear" for c in group),
                d1_pair_unclear=sum(c["d1_sense"] == "unclear" for c in paired),
                luna_pair_unclear=sum(c["luna_sense"] == "unclear" for c in paired),
                pos_conflicts=p,
                sense_conflicts=s,
                **{k: int(v) for k, v in flags.items()},
                delta=int(r["baseline"]) - int(r["human_level"]),
            )
        )
    if not rows:
        raise ValueError("No observed wordfreq forms")
    report = {}
    for cohort in ("150", "50"):
        group = [r for r in rows if r["cohort"] == cohort]
        report[cohort] = dict(
            n=len(group),
            underestimated=sum(r["delta"] <= -2 for r in group),
            within_one=sum(abs(r["delta"]) <= 1 for r in group),
            overestimated=sum(r["delta"] >= 2 for r in group),
            contexts_by_count=[sum(r["contexts"] == n for r in group) for n in range(3)],
            pair_contexts_by_count=[sum(r["pair_contexts"] == n for r in group) for n in range(3)],
        )
        for name in flags:
            selected = [r for r in group if r[name]]
            report[cohort][name] = dict(
                flagged=len(selected),
                delta_plus_one=sum(r["delta"] == 1 for r in selected),
                delta_minus_two=sum(r["delta"] == -2 for r in selected),
                within_one=sum(abs(r["delta"]) <= 1 for r in selected),
                overestimated=sum(r["delta"] >= 2 for r in selected),
                detected=sum(r["delta"] <= -2 for r in selected),
            )
    return rows, report
