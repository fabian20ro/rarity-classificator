import json
from pathlib import Path
import runpy

import pytest

api = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "docs/research/2026-12-18-nemotron-strict-run/run.py")
)


@pytest.fixture
def campaign(tmp_path, monkeypatch):
    replay = api["replay"]
    monkeypatch.setitem(
        replay.__globals__,
        "request",
        lambda f, r, a: {"arm": a, "questions": {"ro_score": {"criteria": list("abcde")}}},
    )
    events = []

    def answer(level):
        def collect(session, q):
            events.append(q["arm"])
            p = dict.fromkeys("01234", 0)
            p[str((level if q["arm"] == "defined" else 4) - 1)] = 1
            a = dict(type="score", legend=dict(zip("01234", "abcde")), probabilities=p)
            return dict(
                request=q,
                start=len(events),
                end=len(events) + 0.5,
                response=dict(
                    model=api["MODEL"], usage={"input_tokens": 206}, answers={"ro_score": a}
                ),
            )

        monkeypatch.setitem(replay.__globals__, "collect", collect)

    rows = [
        dict(
            word_id="1",
            word="test",
            defined="one",
            control="two",
            defined_tokens=100,
            control_tokens=100,
        )
    ]
    return (tmp_path, tmp_path, rows), events, answer


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_control_only_for_defined_three_and_reuse_on_resume(campaign, level):
    args, events, answer = campaign
    answer(level)
    result = api["replay"](*args, session=True)
    assert result[0]["trigger"] == int(level == 3)
    assert api["replay"](*args, session=True) == result
    assert events == (["defined", "control"] if level == 3 else ["defined"])


@pytest.mark.parametrize("issue", ["overlap", "probabilities", "request", "tokens"])
def test_offline_verification_rejects_bad_records(campaign, issue):
    args, _, answer = campaign
    answer(3)
    api["replay"](*args, session=True)
    path = args[0] / "responses/two.json"
    d = json.loads(path.read_text())
    if issue == "overlap":
        d["start"] = 1.2
    elif issue == "probabilities":
        d["response"]["answers"]["ro_score"]["probabilities"]["2"] = 0.2
    elif issue == "request":
        d["request"]["word"] = "wrong"
    else:
        d["response"]["usage"]["input_tokens"] = 100
    path.write_text(json.dumps(d))
    with pytest.raises(ValueError):
        api["replay"](*args)
