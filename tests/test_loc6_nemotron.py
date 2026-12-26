import json

import pytest

from classificator.loc6 import FIELDS, read, write


def inputs(root):
    rows = []
    for i, (word, pos, gender, status) in enumerate(
        [
            ("ată", "N", "F", "existing"),
            ("ata", "N", "M", "pending"),
            ("barem", "N", "N", "pending"),
            ("barem", "N", "M", "pending"),
            ("vechi", "A", "", "inactive"),
            ("alt", "A", "", "unknown"),
            ("lucru", "N", "N", "classified"),
            ("nou", "A", "", "pending"),
        ],
        1,
    ):
        rows.append(
            dict(
                zip(
                    FIELDS,
                    [
                        i,
                        word,
                        pos,
                        gender,
                        4,
                        i,
                        "f" * 64,
                        status not in ("existing", "inactive"),
                        status,
                        "epoch",
                    ],
                )
            )
        )
    pending = [r for r in rows if r["status"] == "pending"]
    write(root / "inventory.csv", FIELDS, rows)
    write(root / "pending.csv", FIELDS[:3], pending)
    (root / "scored").mkdir()
    write(
        root / "scored/scores.csv",
        FIELDS[:3] + ["rarity_level", "route"],
        [dict(r, route="missing_group_median") for r in pending],
    )
    return root / "queue"


def prepare(root):
    from classificator.loc6_nemotron import prepare

    return prepare(root, root / "queue", count=lambda qs: [300] * len(qs))


def test_id_scoped_requests_never_expose_classification(tmp_path):
    out = inputs(tmp_path)
    prepare(tmp_path)
    rows = read(out / "ledger.csv")
    assert [r["word_id"] for r in rows] == ["2", "3", "4", "8"]
    requests = [
        json.loads(line) for line in (out / "requests.jsonl").read_text().splitlines()
    ]
    assert [q["state"]["word"] for q in requests] == ["ata", "barem", "barem", "nou"]
    assert requests[1]["state"]["evidence"]["valid_pos"] == ["substantiv neutru"]
    assert requests[2]["state"]["evidence"]["valid_pos"] == ["substantiv masculin"]
    for q in requests:
        assert set(q) == {"state", "model", "questions"}
        assert set(q["state"]) == {"word", "inventory_type", "evidence"}
        assert set(q["state"]["evidence"]) == {"valid_pos"}


def test_truncated_pending_refused_before_publication(tmp_path):
    out = inputs(tmp_path)
    write(tmp_path / "pending.csv", FIELDS[:3], read(tmp_path / "pending.csv")[:-1])
    with pytest.raises(ValueError, match="pending"):
        prepare(tmp_path)
    assert not out.exists()


def test_blind_panel_holds_out_entire_spelling_families(tmp_path):
    out = inputs(tmp_path)
    prepare(tmp_path)
    blind = read(out / "blind.csv")
    assert set(blind[0]) == {"word_id", "word", "type", "gender"}
    assert {r["word_id"] for r in blind} == {"3", "4", "8"}  # ată/ata overlap
    report = json.loads((out / "manifest.json").read_text())
    assert report["panel"]["missing"]["families"] == 2
    assert report["overlap_ids"] == 1
    assert report["upload_allowed"] is False


def response(q, i):
    a = dict(
        type="score",
        legend=dict(zip("01234", q["questions"]["ro_score"]["criteria"])),
        probabilities=dict(zip("01234", [0, 0, 0, 0.4, 0.6])),
    )
    return dict(
        request=q,
        start=i,
        end=i + 0.5,
        response=dict(
            model=q["model"], usage=dict(input_tokens=406), answers=dict(ro_score=a)
        ),
    )


def test_serial_resume_verifies_prefix_and_keeps_distribution(tmp_path):
    from classificator.loc6_nemotron import execute

    out = inputs(tmp_path)
    fingerprint = prepare(tmp_path)
    calls = []

    def collect(q):
        calls.append(q["state"]["word"])
        if len(calls) == 2:
            raise KeyboardInterrupt
        return response(q, len(calls))

    with pytest.raises(KeyboardInterrupt):
        execute(tmp_path, out, fingerprint, collect)
    execute(tmp_path, out, fingerprint, collect)
    execute(tmp_path, out, fingerprint)
    assert calls == ["ata", "barem", "barem", "barem", "nou"]
    scores = read(out / "run/predictions.csv")
    assert [r["word_id"] for r in scores] == ["2", "3", "4", "8"]
    assert all(
        r["level"] == "5" and r["p4"] == "0.4" and r["p5"] == "0.6" for r in scores
    )


def test_verify_rejects_replaced_snapshot_before_collection(tmp_path):
    from classificator.loc6_nemotron import execute

    out = inputs(tmp_path)
    fingerprint = prepare(tmp_path)
    with (tmp_path / "inventory.csv").open("a") as f:
        f.write("\n")
    with pytest.raises(ValueError, match="snapshot"):
        execute(tmp_path, out, fingerprint, lambda q: pytest.fail("called"))


def test_replay_rejects_changed_probabilities_even_if_median_survives(tmp_path):
    from classificator.loc6_nemotron import execute

    out = inputs(tmp_path)
    fingerprint = prepare(tmp_path)
    counter = iter(range(1, 5))
    execute(tmp_path, out, fingerprint, lambda q: response(q, next(counter)))
    path = next((out / "run/responses").glob("*.json"))
    data = json.loads(path.read_text())
    data["response"]["answers"]["ro_score"]["probabilities"].update(
        {"3": 0.3, "4": 0.7}
    )
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="receipt"):
        execute(tmp_path, out, fingerprint)


def test_changed_baseline_route_cannot_bias_selection(tmp_path):
    out = inputs(tmp_path)
    path = tmp_path / "scored/scores.csv"
    path.write_text(path.read_text().replace("missing_group_median", "unexpected"))
    with pytest.raises(ValueError, match="route"):
        prepare(tmp_path)
    assert not out.exists()


def test_wrong_queue_hash_is_refused_before_any_call(tmp_path):
    from classificator.loc6_nemotron import execute

    out = inputs(tmp_path)
    fingerprint = prepare(tmp_path)
    with (out / "requests.jsonl").open("a") as f:
        f.write("{}\n")
    with pytest.raises(ValueError, match="requests.jsonl"):
        execute(tmp_path, out, fingerprint, lambda q: pytest.fail("called"))


def test_duplicate_payloads_still_require_their_own_receipt(tmp_path):
    from classificator.loc6_nemotron import execute

    out = inputs(tmp_path)
    rows = read(tmp_path / "inventory.csv")
    rows[3]["gender"] = "N"
    write(tmp_path / "inventory.csv", FIELDS, rows)
    fingerprint = prepare(tmp_path)
    counter = iter(range(1, 5))
    execute(tmp_path, out, fingerprint, lambda q: response(q, next(counter)))
    paths = sorted(
        (out / "run/responses").glob("*.json"),
        key=lambda p: json.loads(p.read_text())["start"],
    )
    assert len(paths) == 4
    paths[2].write_bytes(paths[1].read_bytes())
    with pytest.raises(ValueError, match="receipt"):
        execute(tmp_path, out, fingerprint)
