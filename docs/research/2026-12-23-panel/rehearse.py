"""Offline mechanical replay. No real predictions are generated or retained."""

import json
import sys
import tempfile
from pathlib import Path

from panel_runner import execute


def main(pack):
    calls = []

    def fake(role, text):
        calls.append(role)
        if len(calls) == 1002:
            raise KeyboardInterrupt
        return {"gpt": "1", "nemotron": "5", "muse": "3"}[role]

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        try:
            execute(pack, folder, {"synthetic": True}, fake)
        except KeyboardInterrupt:
            if len(calls) != 1002:
                raise
        else:
            raise AssertionError
        assert not (folder / "votes.csv").exists()
        for _ in range(2):
            assert execute(pack, folder, {"synthetic": True}, fake) == 100
        assert calls == ["gpt"] * 1000 + ["nemotron"] * 1001 + ["muse"] * 1000
        cards = json.loads((folder / "cards.json").read_text())
        assert len(cards) == 100 and all(
            set(c) == {"item", "word", "valid_pos"} for c in cards
        )
        print("3,000 synthetic votes. Resume and offline replay verified.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    main(Path(sys.argv[1]))
