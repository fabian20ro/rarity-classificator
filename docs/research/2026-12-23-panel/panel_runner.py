"""One blocking vote per request, in model-major order."""

import csv
import hashlib
import json
import re
import sys
from pathlib import Path

from classificator.evaluation.campaign import _write_json
from classificator.evaluation.dataset import _sha256
from classificator.lock_manager import acquire_output_lock

ROOT = Path(__file__).resolve().parent
PROTOCOL = ROOT.parent / "2026-12-23-independent-1500"
sys.path.insert(0, str(PROTOCOL))
from review import MODELS as V1_SLOTS, shortlist

MODELS = ("gpt", "nemotron", "muse")

POS = {
    "N": "substantiv",
    "A": "adjectiv",
    "I": "interjecție",
    "P": "pronume",
    "V": "verb",
}


def prompt(card):
    template = " ".join(
        line[2:]
        for line in (PROTOCOL / "README.md").read_text().splitlines()
        if line.startswith("> ")
    )
    return template.format(
        word=card["word"],
        valid_pos=", ".join(POS[k] for k in card["valid_pos"].split("|")),
    )


def digest(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def valid(value):
    return isinstance(value, str) and value.strip() in ("1", "2", "3", "4", "5")


def run(cards, out, config, vote, *, lock=None, guard=None):
    with acquire_output_lock(lock or out / "panel"):
        out.mkdir(exist_ok=True, parents=True)
        if (
            not cards
            or len({c["item"] for c in cards}) != len(cards)
            or any(
                set(c) != {"item", "word", "valid_pos"}
                or not re.fullmatch("[a-z0-9]+", c["item"])
                for c in cards
            )
        ):
            raise ValueError("Invalid blind cards")
        texts = {c["item"]: prompt(c) for c in cards}
        binding = digest([config, texts, list(texts), MODELS])
        manifest = out / "config.json"
        expected = dict(binding=binding, config=config)
        if manifest.exists():
            if json.loads(manifest.read_text()) != expected:
                raise ValueError("Changed panel configuration")
        else:
            if list(out.glob("*.json")):
                raise ValueError("Missing configuration")
            _write_json(manifest, expected)
        results = {i: dict(item=i) for i in texts}
        pending = []
        receipts = set(out.glob("*.json")) - {
            manifest,
            out / "cards.json",
            out / "answers.json",
        }
        for model in MODELS:
            for item, text in texts.items():
                path = out / f"{model}-{item}.json"
                attempts = []
                if path in receipts:
                    receipts.remove(path)
                    saved = json.loads(path.read_text())
                    attempts = saved.get("attempts", [])
                    if (
                        not 1 <= len(attempts) <= 3
                        or any(valid(x) for x in attempts[:-1])
                        or saved.get("seal") != digest([binding, item, model, attempts])
                    ):
                        raise ValueError("Invalid vote receipt")
                    if valid(attempts[-1]):
                        results[item][model] = attempts[-1].strip()
                        continue
                pending.append((model, item, path, attempts))
        if receipts or (pending and (out / "votes.csv").exists()):
            raise ValueError("Unexpected or missing receipt")
        for model, item, path, attempts in pending:
            while len(attempts) < 3:
                if guard:
                    guard(model)
                attempts.append(None)
                _write_json(
                    path,
                    dict(
                        attempts=attempts, seal=digest([binding, item, model, attempts])
                    ),
                )
                try:
                    answer = vote(model, texts[item])
                except Retryable:
                    answer = None
                attempts[-1] = answer
                _write_json(
                    path,
                    dict(
                        attempts=attempts, seal=digest([binding, item, model, attempts])
                    ),
                )
                if valid(answer):
                    results[item][model] = answer.strip()
                    break
            else:
                raise RuntimeError("Attempts exhausted: " + model + " " + item)
        tmp = out / "votes.tmp"
        with tmp.open("w", newline="") as f:
            writer = csv.DictWriter(f, ["item", *MODELS], lineterminator="\n")
            writer.writeheader()
            writer.writerows(results.values())
        tmp.replace(out / "votes.csv")

        report = out / "agreement.tmp"
        with report.open("w", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(["item", "gpt_muse_gap", "gpt_muse_agreed", "nemotron"])
            for item, row in results.items():
                gap = abs(int(row["gpt"]) - int(row["muse"]))
                writer.writerow(
                    [item, gap, row["gpt"] if gap == 0 else "", row["nemotron"]]
                )
        report.replace(out / "agreement.csv")
        return results


class Retryable(Exception):
    """A completed failed attempt, unlike an interrupted transport."""


def execute(pack, out, config, vote, guard=None):
    manifest = PROTOCOL / "results/manifest.json"
    if (
        _sha256(manifest)
        != "c37fe56182ac81bc854737f3694c743344fcfd97bf32a99d35c2ffc4ac210398"
    ):
        raise ValueError("Changed frozen manifest")
    pins = json.loads(manifest.read_text())

    def read(name):
        p = pack / "dev" / name
        if not p.is_file() or _sha256(p) != pins["outputs"]["dev/" + name]:
            raise ValueError("Missing or changed " + name)
        with p.open(newline="") as f:
            return list(csv.DictReader(f))

    cards = read("blind.csv")
    if _sha256(pack / "dev/audit.csv") != pins["outputs"]["dev/audit.csv"]:
        raise ValueError("Changed audit.csv")
    if (
        _sha256(PROTOCOL / "README.md") != pins["protocol"]
        or _sha256(PROTOCOL / "review.py") != pins["review"]
    ):
        raise ValueError("Protocol mismatch")
    binding = dict(
        models=config,
        protocol=pins["protocol"],
        code=[
            _sha256(ROOT / name)
            for name in ("panel_runner.py", "panel_adapters.py", "panel_cli.py")
        ],
    )
    with acquire_output_lock(
        Path.home() / ".cache" / "rarity-classificator" / "independent-panel"
    ):
        votes = run(cards, out, binding, vote, guard=guard)
        current = {r["item"]: int(r["level"]) for r in read("audit.csv")}
        panel = {
            k: {m: int(row[m]) for m in MODELS} | {"current": current[k]}
            for k, row in votes.items()
        }
        # V1 ranks unordered votes. Adapt positional slots only at that boundary.
        ranked_input = {
            k: dict(zip(V1_SLOTS, (row[m] for m in MODELS), strict=True))
            | {"current": row["current"]}
            for k, row in panel.items()
        }
        selected = shortlist(cards, ranked_input)
        _write_json(out / "cards.json", selected)
        return len(selected)
