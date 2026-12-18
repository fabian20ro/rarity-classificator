"""Generate paired Romanian Score requests from the private pilot archive."""

import copy
import hashlib
import json
from pathlib import Path
import sys

MODEL = "nvidia-nemotron-3.5-decision-8b"
ARMS = ("original", "pos", "spelling", "spelling_pos")
GUIDE = (
    " Citește ținta literă cu literă, ca într-un text românesc redactat corect. "
    "Tratează a, ă și â, i și î, s și ș, t și ț ca litere distincte. "
    "Verifică dacă sensul care îți vine în minte se scrie exact cu literele indicate. "
    "Exclude sensurile care ar necesita schimbarea unei singure litere, inclusiv în texte "
    "scrise fără diacritice. Dintre sensurile rămase, estimează familiaritatea celui mai "
    "cunoscut. O grafie fără semne diacritice poate fi perfect obișnuită."
)


def variant(original, arm):
    if arm not in ARMS:
        raise ValueError("Unknown arm")
    q = copy.deepcopy(original)
    state = q["state"]
    evidence = state["evidence"]
    if (
        q["model"] != MODEL
        or set(q) != {"model", "state", "questions"}
        or set(q["questions"]) != {"ro_score"}
        or set(state) != {"word", "form_contract", "inventory_type", "evidence"}
        or state["form_contract"] is not None
        or set(evidence) != {"valid_pos", "coverage", "senses"}
        or any(
            set(s)
            - {
                "context",
                "context_incomplete",
                "definition",
                "grammar",
                "number_restriction",
                "pos",
                "usage_labels",
            }
            for s in evidence["senses"]
        )
    ):
        raise ValueError("Unexpected pilot input")
    if arm.endswith("pos"):
        evidence["senses"] = []
    if arm.startswith("spelling"):
        state["litere_exacte"] = " · ".join(state["word"])
        q["questions"]["ro_score"]["instructions"] += GUIDE
    return q


def digest(q):
    return hashlib.sha256(json.dumps(q, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def grid(pilot):
    for path in sorted((pilot / "records").glob("*.json")):
        original = json.loads(path.read_text())["request"]
        for arm in ARMS:
            yield path.stem, arm, variant(original, arm)


def prepare(pilot, work):
    requests = work / "requests"
    requests.mkdir()
    seen = set()
    for wid, arm, q in grid(pilot):
        key = digest(q)
        if key not in seen and arm != "original":
            (requests / (key + ".json")).write_text(json.dumps(q, ensure_ascii=False))
        seen.add(key)
    if len(seen) != 678 or len(list(requests.iterdir())) != 478:
        raise ValueError("Unexpected pilot grid")


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
