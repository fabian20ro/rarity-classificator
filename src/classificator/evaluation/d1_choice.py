"""Native D1 Choice responses and frozen request identity."""

import json
import math
from pathlib import Path

import requests

from ..lock_manager import acquire_output_lock
from ..scoring.d1 import D1Scorer, _unique_object
from .semantic_campaign import _save, prepare_records, publish_predictions

LABELS = ("compatible", "incompatible", "unclear")


def decode_compatibility(raw, *, labels=LABELS):
    value = json.loads(raw, object_pairs_hook=_unique_object)
    if set(value["answers"]) != {"compatibility"}:
        raise ValueError("Expected only compatibility answer")
    answer = value["answers"]["compatibility"]
    probs = answer["probabilities"]
    if answer.get("type") != "choice" or set(probs) != set(labels):
        raise ValueError("Expected configured Choice probabilities")
    if any(
        type(p) not in (int, float) or not math.isfinite(p) or not 0 <= p <= 1
        for p in probs.values()
    ):
        raise ValueError("Invalid probability")
    if not math.isclose(sum(probs.values()), 1, abs_tol=1e-6):
        raise ValueError("Probabilities must sum to one")
    choice = answer["choice"]
    if choice not in labels or probs[choice] != max(probs.values()):
        raise ValueError("Choice must be a maximal-probability label")
    # Conservative deterministic tie policy: abstain even if API picks a tied class.
    predicted = choice if sum(p == probs[choice] for p in probs.values()) == 1 else "unclear"
    return predicted, probs


def _validate_request(receipt, row, question, model):
    request = receipt["request"]
    identity = receipt["model_identity"]
    if (
        identity["key"] != model
        or identity["type"] != "decision"
        or len(identity["loaded_instances"]) != 1
        or request["model"] != identity["loaded_instances"][0]["id"]
    ):
        raise ValueError("Receipt model provenance differs")
    if (
        set(request) != {"model", "state", "questions"}
        or request["state"] != row["state"]
        or request["questions"] != dict(compatibility=question)
    ):
        raise ValueError("Receipt checkpoint request differs from frozen inputs")
    criteria = list(question["criteria"])
    if list(request["questions"]["compatibility"]["criteria"]) != criteria or (
        "question" in row and list(receipt["question"]["criteria"]) != criteria
    ):
        raise ValueError("Choice checkpoint request order changed")


def validate_compatibility_receipt(receipt, row, question, model):
    if receipt.get("status") != "complete":
        raise RuntimeError("Incomplete/failed checkpoint; explicit recovery required")
    if any(receipt.get(k) != v for k, v in row.items()):
        raise ValueError("Changed checkpoint")
    _validate_request(receipt, row, question, model)
    predicted, probs = decode_compatibility(receipt["response"], labels=question["criteria"])
    if receipt["prediction"] != predicted:
        raise ValueError("Changed checkpoint prediction")
    return predicted, probs


def _request_choice(scorer, path, row, question):
    identity = scorer.preflight()
    payload = dict(
        model=identity["loaded_instances"][0]["id"],
        state=row["state"],
        questions=dict(compatibility=question),
    )
    receipt = dict(**row, request=payload, status="started", response="")
    # Persist intent before transport. An interrupted request requires explicit recovery.
    _save(path, receipt)
    try:
        response = scorer.http.post(scorer.base_url + "/v1/systemone", json=payload, timeout=120)
        receipt["response"] = response.text
        response.raise_for_status()
        label, _ = decode_compatibility(response.text, labels=question["criteria"])
    except (ValueError, KeyError, TypeError, requests.RequestException) as exc:
        _save(path, dict(receipt, status="failed", error=str(exc)))
        raise RuntimeError("Choice request failed; checkpoint retained") from exc
    receipt.update(status="complete", prediction=label, model_identity=identity)
    _save(path, receipt)
    return receipt


def collect_choices(
    output_dir, rows, config, *, key, project, http, fields=None, local_receipt=None
):
    """Reuse the validated prefix, then execute one native Choice at a time."""
    out = Path(output_dir)
    with acquire_output_lock(out / "campaign"):
        records = prepare_records(out, config, rows, key)
        scorer = D1Scorer(model=config["model"], http=http)
        predictions = []
        for row in rows:
            path = records / (row[key] + ".json")
            if path.exists():
                receipt = json.loads(path.read_text())
            else:
                receipt = local_receipt(row) if local_receipt else None
                if receipt is None:
                    question = row.get("question", config["question"])
                    receipt = _request_choice(scorer, path, row, question)
                else:
                    _save(path, receipt)
            predictions.append(project(row, receipt, config["model"]))
        return publish_predictions(out, config["inputs"], predictions, fields=fields)
