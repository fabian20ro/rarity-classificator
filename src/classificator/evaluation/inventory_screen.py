"""Estimate native Score demand from exact forms and local evidence."""

import json
from .definite_nouns import definite_lemmas
from collections import defaultdict

from .combined_export import inventory_forms
from .audit_judge_evidence import POS
from .d1_observed_pos import QUESTION, _categories, category_match
from .dataset import _read_csv


def screen_csv(
    inventory, fineweb, observations, sample, loc, alternatives, cached, *, sense_pos=None
):
    saved, forms = inventory_forms(inventory, fineweb)
    groups = defaultdict(list)
    for r in _read_csv(observations, {"word", "document", "prediction", "alignment"}):
        if (
            r["word"] not in forms
            or r["prediction"] not in QUESTION["criteria"]
            or r["alignment"]
            not in {
                "unique",
                "repeated_same_category",
                "missing_exact_span",
                "tokenization_mismatch",
                "multiple_categories",
            }
        ):
            raise ValueError("Invalid POS observation")
        groups[r["word"]].append(r)
    ids = defaultdict(list)
    for wid, r in saved.items():
        ids[r["word"]].append(wid)
    nouns = {r["word"] for r in saved.values() if r["type"] == "N"}
    rows = []
    for word, (source, base, n) in forms.items():
        if word in sample or source == "human" or (base == 4 and n < 2):
            continue
        pair = groups[word]
        if (
            len(pair) != min(2, n)
            or len({r["document"] for r in pair}) != len(pair)
            or any(not r["document"] for r in pair)
        ):
            raise ValueError("Invalid document grid")
        codes = loc[word]
        extra = (sense_pos or {}).get(word, set())
        allowed = _categories({POS.get(c, "unknown") for c in codes} | extra)
        matches = [
            category_match(r["prediction"], allowed)
            if r["alignment"] in {"unique", "repeated_same_category"}
            else "unclear"
            for r in pair
        ]
        common = (
            len(pair) == 2
            and len({r["prediction"] for r in pair}) == 1
            and matches == ["compatible"] * 2
        )
        action = ("reuse_score" if word in cached else "need_score") if common else "no_pair"
        alt = (0, 0)
        if base != 4:
            alt = alternatives[ids[word][0]]
            action = (
                "no_alternative"
                if not any(alt)
                else "spelling_conflict"
                if "incompatible" in matches
                else "no_conflict"
            )
            lemma = word[:-1] + "ă"
            if (
                action == "spelling_conflict"
                and word.endswith("a")
                and lemma in nouns
                and matches == ["incompatible"] * 2
                and all(
                    definite_lemmas(word, r["prediction"], json.loads(r["occurrences_json"]))
                    == [lemma]
                    for r in pair
                )
            ):
                action = "definite_noun"
        rows.append(
            dict(
                word=word,
                word_ids="|".join(ids[word]),
                baseline=base,
                loc_pos="|".join(sorted(codes)),
                sense_pos="|".join(sorted(extra)),
                documents=n,
                observations="|".join(r["prediction"] for r in pair),
                matches="|".join(matches),
                inventory_alt=alt[0],
                wordfreq_alt=alt[1],
                action=action,
            )
        )
    return rows
