"""Reproduce LOC6 consumer counts from a campaign and generation ID export."""

import json
import runpy
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from classificator.loc6 import read, score, validate, write


def impact(root, generation_ids, consumer):
    report = validate(root)
    grid = runpy.run_path(str(consumer))["export"]
    generation = set(generation_ids.read_text().splitlines())
    rows = read(root / "inventory.csv")
    existing = [r for r in rows if r["status"] == "existing"]
    active = [r for r in rows if r["status"] != "inactive"]
    pending = [r for r in active if r["status"] == "pending"]
    if not generation <= {r["word_id"] for r in active}:
        raise ValueError("Different generation inventory")
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        write(folder / "pending.csv", ["word_id", "word", "type"], existing)
        old_scores = score(folder)
    levels = {r["word_id"]: r["rarity_level"] for r in read(root / "scored/scores.csv")}

    def histogram(records):
        return Counter(r["rarity_level"] for r in records)

    def consumers(candidate):
        dataset = [
            (
                r["word_id"],
                r["word"],
                r["type"],
                r["gender"],
                candidate.get(r["word_id"], r["rarity_level"]),
                "f",
            )
            for r in active
        ]
        usable, conflicts, _ = grid(dataset)
        return dict(
            phrases=Counter(r[4] for r in dataset if r[0] in generation),
            grid=histogram(usable),
            keys=len(usable),
            conflicts=len(conflicts),
        )

    old_words = {r["word"] for r in existing}
    return dict(
        status=Counter(r["status"] for r in rows),
        existing=histogram(existing),
        existing_baseline=histogram(old_scores),
        pending_forms=len({r["word"] for r in pending}),
        overlap_ids=sum(r["word"] in old_words for r in pending),
        active_forms=len({r["word"] for r in active}),
        active_before=histogram(active),
        before=consumers({}),
        after=consumers(levels),
        audit=report,
    )


if __name__ == "__main__":
    print(json.dumps(impact(*map(Path, sys.argv[1:])), indent=2))
