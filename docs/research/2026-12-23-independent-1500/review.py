"""Rank only complete development predictions. Never pass audit columns to raters."""

import hashlib
from statistics import median

MODELS = ("gpt", "qwen", "muse")


def shortlist(blind, predictions):
    cards = {r["item"]: r for r in blind}
    if (
        len(blind) != 1000
        or len(cards) != 1000
        or any(set(r) != {"item", "word", "valid_pos"} for r in blind)
    ):
        raise ValueError("Expected 1,000 distinct blind development cards")
    if predictions.keys() != cards.keys():
        raise ValueError("Incomplete panel")
    ranked = []
    for item, row in predictions.items():
        if set(row) != set(MODELS) | {"current"} or any(
            type(x) is not int or not 1 <= x <= 5 for x in row.values()
        ):
            raise ValueError("Invalid prediction")
        votes = [row[m] for m in MODELS]
        span = max(votes) - min(votes)
        gap = abs(row["current"] - median(votes))
        if max(span, gap) < 2:
            continue
        support = sum(abs(x - row["current"]) >= 2 for x in votes)
        tie = hashlib.sha256(("review-v1|" + item).encode()).hexdigest()
        ranked.append((-max(span, gap), -gap, -support, -span, tie, item))
    chosen = [entry[-1] for entry in sorted(ranked)[:100]]
    return [
        cards[k]
        for k in sorted(
            chosen, key=lambda k: hashlib.sha256(("show-v1|" + k).encode()).digest()
        )
    ]
