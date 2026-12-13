import hashlib
import json
import requests
import pytest
from unittest.mock import Mock

from scripts.run_d1_score_experiment import main
from tests.test_d1_usage import fixture
from tests.test_d1_scorer import models, response as base_response
from tests.test_d1_score_mode import QUESTION, native


def response(value):
    result = base_response(value)
    result.json.return_value = value
    return result


@pytest.mark.parametrize("generator", ["idle", "closed"])
@pytest.mark.parametrize("run_kind", ["usage-v1", "numeric-v1"])
def test_protocol_runs_usage_collector_sequentially_and_unloads_owned_model(
    tmp_path, monkeypatch, generator, run_kind
):
    arm = "A" if run_kind == "usage-v1" else "observed_raw"
    vocab, pack = fixture(tmp_path)
    out = tmp_path / "run"
    (out / "inputs/150").mkdir(parents=True)
    (out / "questions").mkdir()
    (out / "inputs/150/vocabulary.csv").write_bytes(vocab.read_bytes())
    (out / "questions" / f"{arm}.json").write_text(json.dumps(QUESTION))
    model = tmp_path / "weights"
    model.write_bytes(b"local-test-model")
    hashes = {
        str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in out.rglob("*")
        if p.is_file()
    }
    protocol = dict(
        generator_allow_connection_refused=True,
        kind=run_kind,
        model="d1-3b",
        model_file=str(model),
        model_file_sha256=hashlib.sha256(model.read_bytes()).hexdigest(),
        inputs=hashes,
        implementation={},
        runtime=dict(
            context_length=16384, eval_batch_size=16384, physical_batch_size=16384, parallel=1
        ),
        max_requests=2,
        schedule=[["150", arm]],
        package_dir=str(pack),
    )
    (out / "protocol.json").write_text(json.dumps(protocol))
    (out / "protected-inputs.json").write_text("{}")
    state = {"loaded": False, "requests": [], "unloaded": []}

    class HTTP:
        def request(self, method, url, **kw):
            if url.endswith("/api/status"):
                if generator == "closed":
                    raise requests.ConnectionError("down") from ConnectionRefusedError(
                        "local server closed"
                    )
                return response({})
            if url.endswith("/api/v1/models"):
                data = models()
                if not state["loaded"]:
                    data["models"][0]["loaded_instances"] = []
                return response(data)
            if url.endswith("/api/v1/models/load"):
                state["loaded"] = True
                return response(
                    dict(
                        instance_id=models()["models"][0]["loaded_instances"][0]["id"],
                        load_config=protocol["runtime"],
                    )
                )
            if url.endswith("/v1/systemone"):
                state["requests"].append(kw["json"])
                return response(native())
            raise AssertionError(url)

        def get(self, url, **kw):
            return self.request("GET", url, **kw)

        def post(self, url, **kw):
            return self.request("POST", url, **kw)

    monkeypatch.setattr("scripts.run_d1_score_experiment.requests.Session", HTTP)

    def command(args, **kw):
        if args[0] == "/usr/bin/vm_stat":
            return "page size of 16384\nPages free: 1000000.\nPages inactive: 0.\nPages speculative: 0.\n"
        if args[0] == "/usr/bin/memory_pressure":
            return "system has 38654705664\nfree percentage: 80%"
        return "test-runtime"

    monkeypatch.setattr("scripts.run_d1_score_experiment.subprocess.check_output", command)

    def run(args, **kw):
        state["unloaded"].append(args)
        state["loaded"] = False
        return Mock()

    monkeypatch.setattr("scripts.run_d1_score_experiment.subprocess.run", run)
    main(out)
    assert [p["state"]["word"] for p in state["requests"]] == ["ata", "ață"]
    assert all(
        ("usage" in p["state"]["evidence"]) == (run_kind == "numeric-v1") for p in state["requests"]
    )
    assert len(state["unloaded"]) == 1
    assert (out / "campaigns/150" / arm / "predictions.csv").exists()
