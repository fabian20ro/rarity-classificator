import json
import pytest
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1] / "docs/research"
BASE = ROOT / "2026-12-20-nemotron-coherence"
HERE = ROOT / "2026-12-20-nemotron-serial"


def test_reconcile_only_documented_loc_collision():
    prep = runpy.run_path(str(BASE / "prepare.py"))
    words = ["mânca", "test"]
    forms = [
        dict(word=w, word_ids="118802" if w == "mânca" else "2", action="no_signal") for w in words
    ]
    lex = [dict(word=w, loc_detail="T|VT") for w in words]
    ids = [
        dict(word=r["word"], word_id=r["word_ids"], decision_source="baseline", type="V")
        for r in forms
    ]
    first, second = prep["plan"](forms, lex, ids, [], dict(ro_score={}), resolve_loc=True)
    assert first[0] == "pending"
    assert first[1]["state"]["evidence"]["valid_pos"] == ["verb tranzitiv"]
    assert second[0] == "hold_pos"


def test_resume_after_interrupt_and_offline_replay(tmp_path):
    run = runpy.run_path(str(HERE / "run.py"))["execute"]
    rows = [
        dict(word=w, word_ids=str(i), request=w, tokens="600")
        for i, w in enumerate(("a", "b", "c"))
    ]
    calls = []

    def collect(q):
        calls.append(q["state"]["word"])
        if calls == ["a", "b"]:
            raise KeyboardInterrupt
        i = len(calls)
        return dict(
            request=q,
            start=i,
            end=i + 0.5,
            response=dict(
                model=q["model"],
                usage=dict(input_tokens=706),
                answers=dict(
                    ro_score=dict(
                        type="score",
                        legend={str(j): j for j in range(5)},
                        probabilities=dict(zip("01234", [0, 0, 1, 0, 0])),
                    )
                ),
            ),
        )

    def jobs():
        for r in rows:
            yield (
                r,
                dict(
                    model="nvidia-nemotron-3.5-decision-8b",
                    state=dict(word=r["word"]),
                    questions=dict(ro_score=dict(criteria=list(range(5)))),
                ),
            )

    with pytest.raises(KeyboardInterrupt):
        run(jobs(), tmp_path, collect)
    assert len((tmp_path / "scores.csv").read_text().splitlines()) == 2
    run(jobs(), tmp_path, collect)
    assert calls == ["a", "b", "b", "c"]
    before = (tmp_path / "scores.csv").read_bytes()
    assert len(before.splitlines()) == 4
    run(jobs(), tmp_path)
    assert (tmp_path / "scores.csv").read_bytes() == before


def test_pilot_selects_only_longest_and_verifies_inputs(tmp_path):
    import hashlib
    import csv

    run = runpy.run_path(str(HERE / "run.py"))
    path = tmp_path / "requests.jsonl"
    ledger = tmp_path / "ledger.csv"
    with path.open("w") as stream, ledger.open("w", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["word", "status", "request", "line", "tokens"])
        writer.writerow(["protected", "protected", "", "", ""])
        for i in range(12):
            q = {"state": {"word": str(i)}}
            stream.write(json.dumps(q) + "\n")
            writer.writerow([i, "pending", run["digest"](q), i + 1, 500 + i])
    report = {
        "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (ledger, path)}
    }
    assert [r["word"] for r, _ in run["jobs"](tmp_path, report, pilot=True)] == [
        str(i) for i in range(11, 1, -1)
    ]
    path.write_text("")
    with pytest.raises(ValueError, match="Changed"):
        list(run["jobs"](tmp_path, report, pilot=True))


def test_campaign_rejects_competing_writer_and_missing_prefix(tmp_path):
    import fcntl

    run = runpy.run_path(str(HERE / "run.py"))
    with (tmp_path / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with pytest.raises(BlockingIOError):
            run["execute"]([], tmp_path)
    (tmp_path / "responses").mkdir(exist_ok=True)
    (tmp_path / "responses/b.json").write_text("{}")
    with pytest.raises(ValueError, match="prefix"):
        run["execute"](
            [({"request": "a"}, {}), ({"request": "b"}, {})],
            tmp_path,
            lambda q: pytest.fail("Unexpected call"),
        )


def test_wrong_model_is_never_saved(tmp_path):
    run = runpy.run_path(str(HERE / "run.py"))
    row = dict(request="a", tokens=500)

    def collect(q):
        return dict(
            request=q,
            start=1,
            end=2,
            response=dict(model="other", answers=dict(ro_score=dict(probabilities={}))),
        )

    with pytest.raises(ValueError):
        run["execute"]([(row, {})], tmp_path, collect)
    assert not list((tmp_path / "responses").glob("*.json"))
    assert not (tmp_path / "scores.csv").exists()
