"""One isolated Codex session or one already loaded LM Studio instance."""

import os
import subprocess
import tempfile

from panel_runner import Retryable

from classificator.evaluation.codex_judge import native_answer

URL = "http://127.0.0.1:1234"


def catalog(session):
    reply = session.get(URL + "/api/v1/models", timeout=10, allow_redirects=False)
    reply.raise_for_status()
    return reply.json()["models"]


def loaded_instance(session, spec):
    loaded = [
        (m, i)
        for m in catalog(session)
        if m["type"] in ("llm", "decision")
        for i in m["loaded_instances"]
    ]
    if len(loaded) != 1:
        raise RuntimeError("Expected exactly one loaded local model")
    model, instance = loaded[0]
    if (
        any(
            model[k] != spec[k]
            for k in ("key", "architecture", "format", "size_bytes", "type")
        )
        or model["quantization"]["name"] != spec["quantization"]
        or instance["id"] != spec["key"]
        or instance["config"]["parallel"] != 1
        or instance["config"]["context_length"] != spec["context"]
    ):
        raise RuntimeError("Unexpected loaded model configuration")
    return instance


def local_vote(session, spec, text):
    instance = loaded_instance(session, spec)
    if spec["type"] == "decision":
        return decision_vote(session, instance["id"], text)
    reply = session.post(
        URL + "/v1/chat/completions",
        json=dict(
            model=instance["id"],
            messages=[dict(role="user", content=text)],
            temperature=0,
            reasoning_effort=spec["effort"],
            max_tokens=1024,
            stream=False,
        ),
        timeout=(10, 240),
        allow_redirects=False,
    )
    if reply.status_code in (429, 500, 502, 503):
        raise Retryable()
    reply.raise_for_status()
    try:
        data = reply.json()
        if data["model"] != instance["id"]:
            raise RuntimeError("Response identity changed")
        (choice,) = data["choices"]
        message = choice["message"]
        if message.get("tool_calls") or message.get("function_call"):
            raise RuntimeError("Unexpected tool call")
        if choice["finish_reason"] != "stop" or not isinstance(message["content"], str):
            raise Retryable()
        return message["content"]
    except (ValueError, TypeError, KeyError) as exc:
        raise Retryable() from exc


def decode(receipt):
    try:
        answer = native_answer(receipt)
    except ValueError as exc:
        raise Retryable() from exc
    return str(answer) if type(answer) is int else ""


def gpt_vote(spec, text):
    with tempfile.TemporaryDirectory() as cwd:
        args = [
            "codex",
            "exec",
            "--ignore-user-config",
            "--ignore-rules",
            "--skip-git-repo-check",
            "--ephemeral",
            "--no-subagents",
            "--json",
            "--sandbox",
            "read-only",
            "--model",
            spec["key"],
        ]
        for setting in (
            f'model_reasoning_effort="{spec["effort"]}"',
            "project_doc_max_bytes=0",
            'web_search="disabled"',
            "features.shell_tool=false",
            "features.apps=false",
            "features.memories=false",
            "features.shell_snapshot=false",
            'developer_instructions="Use no tools. Only answer the supplied rating question."',
        ):
            args.extend(["-c", setting])
        env = {
            k: os.environ[k]
            for k in ("HOME", "PATH", "CODEX_HOME", "TMPDIR", "LANG")
            if k in os.environ
        }
        result = subprocess.run(
            [*args, "-"],
            input=text,
            capture_output=True,
            text=True,
            cwd=cwd,
            env=env,
            timeout=240,
        )
        return decode(
            dict(
                returncode=result.returncode, stdout=result.stdout, stderr=result.stderr
            )
        )


def decision_vote(session, model, text):
    criteria = [
        "Vocabular cotidian de bază",
        "Comun",
        "Familiaritate moderată",
        "Rar, specializat, regional sau literar",
        "Foarte obscur sau puternic arhaic",
    ]
    question = dict(
        type="score",
        instructions="Aplică scala de familiaritate din prompt, în ordinea criteriilor.",
        criteria=criteria,
    )
    reply = session.post(
        URL + "/v1/systemone",
        json=dict(
            model=model, state=dict(prompt=text), questions=dict(ro_score=question)
        ),
        timeout=(10, 240),
        allow_redirects=False,
    )
    if reply.status_code in (429, 500, 502, 503):
        raise Retryable()
    reply.raise_for_status()
    try:
        data = reply.json()
        if data["model"] != model:
            raise RuntimeError("Response identity changed")
        answer = data["answers"]["ro_score"]
        if answer["type"] != "score" or answer["legend"] != dict(
            zip("01234", criteria)
        ):
            raise RuntimeError("Decision scale changed")
        probs = answer["probabilities"]
        if (
            set(probs) != set("01234")
            or not all(type(x) in (float, int) and 0 <= x <= 1 for x in probs.values())
            or abs(sum(probs.values()) - 1) > 1e-6
        ):
            raise Retryable()
        return str(
            next(
                i + 1
                for i in range(5)
                if sum(probs[str(j)] for j in range(i + 1)) >= 0.5
            )
        )
    except (ValueError, TypeError, KeyError) as exc:
        raise Retryable() from exc
