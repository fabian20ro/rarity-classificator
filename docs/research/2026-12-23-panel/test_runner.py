import csv
from pathlib import Path

import pytest
from panel_runner import run


def test_resume_at_interrupted_vote_and_export_only_after_completion(tmp_path):
    cards = [
        dict(item="a", word="ață", valid_pos="N|V"),
        dict(item="b", word="altul", valid_pos="P"),
    ]
    calls = []

    def vote(model, text):
        calls.append(model)
        assert "current" not in text and "item" not in text
        if len(calls) == 2:
            raise KeyboardInterrupt
        return "3"

    with pytest.raises(KeyboardInterrupt):
        run(cards, tmp_path, {"version": 1}, vote)
    assert not (tmp_path / "votes.csv").exists()
    run(cards, tmp_path, {"version": 1}, vote)
    run(cards, tmp_path, {"version": 1}, vote)
    assert calls == ["gpt"] * 3 + ["nemotron"] * 2 + ["muse"] * 2
    with (tmp_path / "votes.csv").open() as f:
        assert list(csv.DictReader(f)) == [
            dict(item=k, gpt="3", nemotron="3", muse="3") for k in "ab"
        ]


def test_guard_retry_limit_replay_and_lock(tmp_path):
    cards = [dict(item="a", word="ață", valid_pos="N|V")]
    calls = []

    def vote(model, text):
        assert "„ață”" in text and "substantiv, verb" in text
        with pytest.raises(RuntimeError):
            run(cards, tmp_path, {}, vote)
        calls.append(model)
        return "4." if len(calls) < 3 else " 4 "

    run(cards, tmp_path, {}, vote)
    assert calls == ["gpt"] * 3 + ["nemotron", "muse"]
    with pytest.raises(ValueError):
        run(cards, tmp_path, {"changed": True}, vote)
    (tmp_path / "gpt-a.json").write_text('{"answer": "5"}')
    with pytest.raises(ValueError):
        run(cards, tmp_path, {}, vote)
    other = tmp_path / "other"
    bad = []
    for _ in range(2):
        with pytest.raises(RuntimeError):
            run(cards, other, {}, lambda *a: bad.append(a) or "0")
    assert len(bad) == 3


def test_local_runtime_rejects_missing_or_changed_identity_before_post():
    from panel_adapters import local_vote

    class Session:
        def get(self, *args, **kwargs):
            return self

        def json(self):
            return {"models": []}

        def raise_for_status(self):
            pass

    with pytest.raises(RuntimeError, match="loaded"):
        local_vote(Session(), {"key": "muse"}, "text")


def test_codex_single_digit_and_refuse_tool_events():
    import json

    from panel_adapters import decode

    from classificator.evaluation.codex_judge import ContaminatedSession

    def receipt(kind):
        events = [
            dict(type="thread.started", thread_id="x"),
            dict(type="turn.started"),
            dict(type="item.completed", item=dict(type=kind, text="5")),
            dict(type="turn.completed"),
        ]
        return dict(stdout="\n".join(map(json.dumps, events)), stderr="", returncode=0)

    assert decode(receipt("agent_message")) == "5"
    with pytest.raises(ContaminatedSession):
        decode(receipt("command_execution"))


def test_dev_only_guard_and_complete_blind_review(tmp_path):
    from panel_runner import execute

    frozen = Path(__file__).resolve().parents[1] / "2026-12-23-independent-1500"
    import json

    manifest = json.loads((frozen / "results/manifest.json").read_text())
    with pytest.raises(ValueError, match="blind"):
        execute(
            tmp_path,
            tmp_path / "results",
            {},
            lambda *args: pytest.fail("unexpected inference"),
        )
    assert manifest["outputs"]["dev/blind.csv"]


def test_preflight_reports_missing_nemotron_and_rejects_live_start():
    from panel_cli import check_local, config

    muse = dict(
        config["muse"], quantization={"name": "4bit"}, loaded_instances=[], type="llm"
    )
    assert check_local([muse]) == {"nemotron": "missing", "muse": "installed"}
    with pytest.raises(RuntimeError):
        check_local([muse], require=True)


def test_guard_persists_interruption_budget(tmp_path):
    cards = [dict(item="a", word="ață", valid_pos="N")]
    calls = []

    def interrupt(*args):
        calls.append(args)
        raise KeyboardInterrupt

    for _ in range(3):
        with pytest.raises(KeyboardInterrupt):
            run(cards, tmp_path, {}, interrupt)
    with pytest.raises(RuntimeError, match="exhausted"):
        run(cards, tmp_path, {}, interrupt)
    assert len(calls) == 3


def test_guard_before_attempt_and_local_response_binding(tmp_path):
    from panel_adapters import local_vote
    from panel_cli import config

    spec = config["muse"]

    class Session:
        status_code = 200

        def get(self, *args, **kwargs):
            self.data = {
                "models": [
                    dict(
                        spec,
                        type="llm",
                        quantization={"name": "4bit"},
                        loaded_instances=[
                            dict(
                                id=spec["key"],
                                config={"parallel": 1, "context_length": 4096},
                            )
                        ],
                    )
                ]
            }
            return self

        def post(self, url, **kwargs):
            assert kwargs["json"]["messages"] == [{"role": "user", "content": "blind"}]
            self.data = dict(model="wrong", choices=[])
            return self

        def json(self):
            return self.data

        def raise_for_status(self):
            pass

    with pytest.raises(RuntimeError, match="identity"):
        local_vote(Session(), spec, "blind")
    cards = [dict(item="a", word="ață", valid_pos="N")]

    def guard(role):
        raise RuntimeError("unloaded")

    with pytest.raises(RuntimeError, match="unloaded"):
        run(cards, tmp_path, {}, lambda *args: "3", guard=guard)
    assert not (tmp_path / "gpt-a.json").exists()


def test_decision_native_score_uses_only_blind_prompt_and_median():
    from panel_adapters import local_vote
    from panel_cli import config

    spec = config["nemotron"]

    class Session:
        status_code = 200

        def get(self, *args, **kwargs):
            self.data = {
                "models": [
                    dict(
                        spec,
                        type="decision",
                        quantization={"name": "Q8_0"},
                        loaded_instances=[
                            dict(
                                id=spec["key"],
                                config={"parallel": 1, "context_length": 4096},
                            )
                        ],
                    )
                ]
            }
            return self

        def post(self, url, **kwargs):
            assert url.endswith("/v1/systemone")
            request = kwargs["json"]
            assert request["state"] == {"prompt": "blind"}
            q = request["questions"]["ro_score"]
            assert q["type"] == "score"
            answer = dict(
                type="score",
                legend=dict(zip("01234", q["criteria"])),
                probabilities=dict(zip("01234", [0.3, 0.15, 0.15, 0.2, 0.2])),
            )
            self.data = dict(model=spec["key"], answers=dict(ro_score=answer))
            return self

        def json(self):
            return self.data

        def raise_for_status(self):
            pass

    assert local_vote(Session(), spec, "blind") == "3"


def test_separate_gpt_muse_from_nemotron(tmp_path):
    cards = [dict(item="a", word="ață", valid_pos="N")]
    run(
        cards,
        tmp_path,
        {},
        lambda model, text: {"gpt": "2", "muse": "2", "nemotron": "5"}[model],
    )
    with (tmp_path / "agreement.csv").open() as f:
        assert list(csv.DictReader(f)) == [
            dict(item="a", gpt_muse_gap="0", gpt_muse_agreed="2", nemotron="5")
        ]


def test_panel_requests_luna_medium_explicitly(monkeypatch):
    from panel_adapters import gpt_vote
    from panel_cli import config

    def capture(args, **kwargs):
        assert args[args.index("--model") + 1] == "gpt-6-luna"
        assert 'model_reasoning_effort="medium"' in args
        raise TimeoutError

    monkeypatch.setattr("panel_adapters.subprocess.run", capture)
    with pytest.raises(TimeoutError):
        gpt_vote(config["gpt"], "blind")
