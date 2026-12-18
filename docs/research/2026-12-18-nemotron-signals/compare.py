"""Simulate reverting defined Score drops using frozen, label-free signals."""

from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

from classificator.evaluation.d1_publication import _rename_exclusive
from classificator.evaluation.judge_comparison import _indexed

ROOT = Path(__file__).resolve().parent.parent
drops = runpy.run_path(str(ROOT / "2026-12-18-nemotron-drops/compare.py"))
pilot = drops["pilot"]


def signals(freq, inventory, lexicon):
    absent = freq is None
    low = not absent and freq < 1e-6
    competitor = inventory or lexicon
    return dict(
        always=True,
        absent=absent,
        low=low,
        weak=absent or low,
        inventory=inventory,
        lexicon=lexicon,
        competitor=competitor,
        weak_or_competitor=absent or low or competitor,
        weak_and_competitor=(absent or low) and competitor,
    )


def inputs():
    rows = drops["frozen"](
        ROOT / "2026-12-18-nemotron-drops/results/pairs.csv",
        "51955bebe428d63d7331c853ab5e39a6152be895fcde5731ba0d7087ac25fb6e",
    )
    alt = drops["frozen"](
        ROOT / "2026-12-15-ambiguity/alternatives.csv",
        "cf18fc3d30bff4a238bf5641abaf2e67093b55ae3eea00c6bb51113a35dc5cb3",
    )
    variants = {r["word_id"]: r for r in alt}
    controls, _ = pilot["controls"]()
    for r in rows:
        key = r["word_id"]
        c = controls[key]
        a = variants[key]
        if r["word"] != a["word"] or any(c[k] != r[k] for k in ("word", "cohort", "human_level")):
            raise ValueError("Mismatched form")
        freq = float(c["wordfreq"]) if c["wordfreq"] else None
        before, after, human = map(int, (r["without"], r["with_senses"], r["human_level"]))
        flags = signals(freq, int(a["inventory"]) > 0, int(a["wordfreq"]) > 0)
        yield dict(
            word_id=key,
            word=r["word"],
            cohort=r["cohort"],
            source=r["source"],
            exact_frequency=c["wordfreq"],
            inventory_count=a["inventory"],
            lexicon_count=a["wordfreq"],
            without=before,
            with_senses=after,
            human_level=human,
            transition="4_to_3"
            if (before, after) == (4, 3)
            else "drop_ge2"
            if before - after >= 2
            else "other",
            avoided_if_reverted=int(abs(after - human) >= 2 > abs(before - human)),
            lost_if_reverted=int(abs(before - human) >= 2 > abs(after - human)),
            **{name: int(flag) for name, flag in flags.items()},
        )


def simulate(group, scope, rule):
    changed = [r for r in group if r[rule] and r["transition"] in scope]
    avoided = sum(r["avoided_if_reverted"] for r in changed)
    lost = sum(r["lost_if_reverted"] for r in changed)
    base = sum(abs(r["with_senses"] - r["human_level"]) >= 2 for r in group)
    return dict(
        n=len(group),
        eligible=sum(r["transition"] in scope for r in group),
        reverted=len(changed),
        avoided=avoided,
        lost=lost,
        severe_before=base,
        severe_after=base - avoided + lost,
        exact_gain=sum(
            (r["without"] == r["human_level"]) - (r["with_senses"] == r["human_level"])
            for r in changed
        ),
    )


def compare(out):
    rows = list(inputs())
    scopes = {"4_to_3": {"4_to_3"}, "drop_ge2": {"drop_ge2"}, "both": {"4_to_3", "drop_ge2"}}
    results = []
    for cohort in ("150", "50", "all"):
        group = [r for r in rows if cohort == "all" or r["cohort"] == cohort]
        for name, scope in scopes.items():
            for rule in signals(None, False, False):
                results.append(
                    dict(cohort=cohort, scope=name, rule=rule, **simulate(group, scope, rule))
                )
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "results"
        stage.mkdir()
        pilot["write"](stage / "pairs.csv", rows)
        pilot["write"](stage / "summary.csv", results)
        _rename_exclusive(stage, out)


if __name__ == "__main__":
    compare(Path(sys.argv[1]))
