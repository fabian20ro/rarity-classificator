"""Reproduce the two local blind packs from archived projections only."""

import csv
import hashlib
import json
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

here = Path(__file__).resolve().parent


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def family(w):
    return "".join(
        x
        for x in unicodedata.normalize("NFD", w.casefold())
        if not unicodedata.combining(x)
    )


def write(path, rows):
    with path.open("x", newline="") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def build(root, out):
    pins = {}

    def read(path):
        p = here.parent / path[1:] if path.startswith("@") else root / path
        pins[path] = sha(p)
        with p.open(newline="") as f:
            yield from csv.DictReader(f)

    history = {}

    def add(name, path):
        history[name] = {r["word"] for r in read(path)}

    add("protected200", "@2026-12-22-final-audit/results/predictions.csv")
    add("reserved", "pilot-2026-10-17/data/internal/reserved_inventory_ids.csv")
    add("fewshot", "omni-few-shot-2026-10-30/anchor-provenance.csv")
    add("anchors", "nemotron-export255-2026-12-22/results/anchors.csv")
    add("unused40", "independent-2026-10-23/selection.csv")
    add("old1000", "independent-1000-2026-10-30/forms.csv")
    add("gpt", "1000-judges-2026-10-31/comparison-inputs/gpt.csv")
    add("qwen", "1000-judges-2026-10-31/comparison-inputs/qwen.csv")
    add("d1", "omni-1000-2026-11-07/comparison/comparison.csv")
    add("held", "nemotron-batch-2026-12-22/package/held.csv")
    add("review83", "nemotron-audit83-2026-12-22/review.csv")
    add("sense50", "nemotron-strict-2026-12-18/audit50/audit.csv")
    add("sense100", "nemotron-sense-100-2026-12-18/predictions.csv")
    add("extra81", "nemotron-extra-81-2026-12-18/predictions.csv")
    add("transfer156", "nemotron-transfer-156-2026-12-19/predictions.csv")
    add("fineweb412", "fineweb-412-2026-12-22/forms.csv")
    add("pairs135", "nemotron-135-2026-12-22/results/pairs.csv")
    add("continuous", "../rarity/runs/continuous_a.csv")
    add("spelling19", "spelling-19-2026-12-23/targets.csv")
    add("agreement15", "@2026-12-23-agreement-15/results/comparison.csv")
    hard = set(history)
    add("context1800", "@2026-12-22-context-1800/results/forms.csv")
    add("recover761", "@2026-12-23-recover-761/results/forms.csv")
    add("risk1605", "@2026-12-23-risk-1605/results/forms.csv")
    add("screen", "screen-28145-2026-12-17/results/screen.csv")
    add("serial", "nemotron-serial-2026-12-20/campaign/scores.csv")
    add("strict", "nemotron-strict-2026-12-18/results/predictions.csv")
    add(
        "minimal",
        "nemotron-prompts16-2026-12-20/recheck60/priority/minimal/campaign/scores.csv",
    )
    add(
        "dictionary",
        "nemotron-prompts16-2026-12-20/recheck60/priority/dictionary/campaign/scores.csv",
    )
    add("drops", "nemotron-freeze255-2026-12-22/results/drops.csv")
    add("priority", "nemotron-freeze255-2026-12-22/results/priority.csv")
    add("gaps", "@2026-12-23-global-audit/results/model_gaps.csv")
    recent = set(history)
    add("legacy", "../rarity/runs/initial_20260215_034523.csv")
    add("rebalance", "../rarity/runs/rb_l4split25k_20260215_134927.csv")
    meta = {
        r["word"]: r for r in read("nemotron-coverage-2026-12-18/results/inventory.csv")
    }
    loc = {
        r["word"]: r["loc"]
        for r in read("nemotron-coverage-2026-12-18/index/forms.csv")
    }
    levels = {}
    members = defaultdict(list)
    for r in read(
        "nemotron-batch-2026-12-22/production-2026-12-22/post-0vepmy9j/snapshot.csv"
    ):
        w = r["word"]
        score = int(r["rarity_level"])
        assert levels.setdefault(w, score) == score
        members[w].append((int(r["word_id"]), r["type"]))
    assert len(levels) == 75147 and levels.keys() == meta.keys() == loc.keys()
    fam = {w: family(w) for w in levels}
    excluded = {k: {family(w) for w in ws} for k, ws in history.items()}

    def clean(keys):
        blocked = set().union(*(excluded[k] for k in keys))
        return {w for w in levels if fam[w] not in blocked}

    eligible = clean(hard)
    fresh = clean(recent)
    alt = {
        w for w, r in meta.items() if int(r["inventory_alt"]) + int(r["wordfreq_alt"])
    }
    multi = {w for w in levels if len(members[w]) > 1 or "|" in loc[w]}
    pools = dict(
        gaps=history["gaps"],
        common={w for w in levels if levels[w] <= 2} & (alt | multi),
        ambiguous=alt | multi,
        frequent4=history["risk1605"],
        rare5={w for w in levels if levels[w] == 5},
    )
    assert history["old1000"] == history["gpt"] == history["d1"]
    assert history["protected200"].issuperset(history["fewshot"])
    assert history["legacy"] == history["rebalance"] == set(levels)
    assert len(history["protected200"]) == 200 and len(history["old1000"]) == 1000
    assert len(history["risk1605"]) == 1605 and len(history["gaps"]) == 1428
    seed = "ro-independent-20261223-v1"

    def rank(label, w):
        return hashlib.sha256(f"{seed}|{label}|{w}".encode()).hexdigest()

    used = set()
    selected = {}

    def take(name, words, n):
        pool = set(words) & eligible
        available = {fam[w] for w in pool} - used
        batch = []
        for w in sorted(pool, key=lambda x: (rank(name, x), x)):
            if fam[w] in used:
                continue
            batch.append(w)
            used.add(fam[w])
            if len(batch) == n:
                break
        if len(batch) != n:
            raise ValueError(name)
        selected[name] = (batch, len(pool), len(available))
        return set(batch)

    dev = take("random", eligible, 300)
    final = take("fresh4", fresh, 350)
    screened = clean(recent - {"screen"}) - fresh
    for level in (1, 2, 3):
        final.update(
            take(f"screen{level}", {w for w in screened if levels[w] == level}, 50)
        )
    for label, n in [
        ("gaps", 100),
        ("common", 150),
        ("ambiguous", 100),
        ("frequent4", 200),
        ("rare5", 150),
    ]:
        dev.update(take(label, pools[label], n))
    assert len(dev) == 1000 and len(final) == 500 and len(used) == 1500
    assert not {fam[w] for w in dev} & {fam[w] for w in final}
    assert set(levels[w] for w in fresh) == {4}
    overlap = []
    for name in sorted(history):
        row = dict(
            source=name,
            policy=(
                "exclude"
                if name in hard
                else (
                    "legacy"
                    if name not in recent
                    else "screen" if name == "screen" else "development_only"
                )
            ),
            source_forms=len(history[name]),
        )
        for tag, group in [("dev", dev), ("final", final)]:
            row[tag + "_exact"] = len(group & history[name])
            row[tag + "_family"] = sum(fam[w] in excluded[name] for w in group)
            if name in hard or (tag == "final" and name in recent - {"screen"}):
                assert row[tag + "_family"] == 0
        overlap.append(row)
    summary = []
    strata = {}
    for name, (batch, total, available) in selected.items():
        counts = Counter(levels[w] for w in batch)
        strata.update({w: name for w in batch})
        summary.append(
            dict(
                pack="dev" if batch[0] in dev else "final",
                stratum=name,
                pool=total,
                available_families=available,
                selected=len(batch),
                **{f"L{k}": counts[k] for k in range(1, 6)},
            )
        )
    blind = {}
    for label, group in [("dev", dev), ("final", final)]:
        packet = []
        records = []
        for w in sorted(group, key=lambda w: rank("order", w)):
            item = rank("id", w)[:24]
            packet.append(dict(item=item, word=w, valid_pos=loc[w]))
            records.append(
                dict(
                    item=item,
                    word=w,
                    stratum=strata[w],
                    family=fam[w],
                    level=levels[w],
                    ids="|".join(str(i) for i, _ in sorted(members[w])),
                    history="|".join(
                        k for k in sorted(history) if fam[w] in excluded[k]
                    ),
                )
            )
        assert all(r["valid_pos"] and r["valid_pos"].strip("|") for r in packet)
        blind[label] = packet, records
    assert len({r["item"] for packet, _ in blind.values() for r in packet}) == 1500
    out.mkdir(exist_ok=True)
    for label, (packet, records) in blind.items():
        directory = out / label
        directory.mkdir(mode=0o700)
        write(directory / "blind.csv", packet)
        write(directory / "audit.csv", records)
    write(out / "overlap.csv", overlap)
    write(out / "strata.csv", summary)
    manifest = dict(
        seed=seed,
        eligible=len(eligible),
        fresh=len(fresh),
        inputs=pins,
        protocol=sha(here / "README.md"),
        builder=sha(Path(__file__)),
        review=sha(here / "review.py"),
        outputs={str(p.relative_to(out)): sha(p) for p in sorted(out.rglob("*.csv"))},
    )
    frozen = here / "results/manifest.json"
    if frozen.exists() and json.loads(frozen.read_text()) != manifest:
        raise ValueError("Frozen manifest mismatch")
    (out / "manifest.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    from tempfile import TemporaryDirectory

    root, dest = map(Path, sys.argv[1:])
    if dest.exists():
        raise FileExistsError(dest)
    with TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "stage"
        build(root, stage)
        stage.rename(dest)
