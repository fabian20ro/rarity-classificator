from pathlib import Path
import json
import runpy
import pytest

HERE = Path(__file__).parents[1] / "docs/research/2026-12-22-nemotron-guarded-batch"
policy = runpy.run_path(str(HERE / "acceptance.py"))


def evaluate():
    report = json.loads((HERE / "report.json").read_text())
    checks = dict.fromkeys(policy["REQUIRED"], True)
    return report, checks


def test_matching_state_is_only_a_proposal():
    result = policy["assess"](*evaluate())
    assert result["scope_matches"] and result["preflight_matches"]
    assert result["approval"] == "pending" and result["upload_authorized"] is False
    assert result["legacy_passed"] is False


@pytest.mark.parametrize("bad", [False, None, 1, "true"])
def test_all_observations_must_be_boolean_true(bad):
    report, checks = evaluate()
    for key in checks:
        assert not policy["assess"](report, dict(checks, **{key: bad}))[
            "preflight_matches"
        ]


def test_missing_check_fails_closed():
    report, checks = evaluate()
    del checks["receipt"]
    assert not policy["assess"](report, checks)["preflight_matches"]


@pytest.mark.parametrize(
    "section,key,value",
    [
        ("quality", "l1_jaccard", 0.999),
        ("quality", "anchor_precision", 0.8),
        ("quality", "anchor_recall", 0.4),
        ("delta_ids", "2", 1691),
        ("delta_forms", "5", 1548),
        ("totals", "held", {"ids": 57, "forms": 55}),
        ("totals", "human_guards", {"ids": 232, "forms": 200}),
    ],
)
def test_changed_scope_fails_closed(section, key, value):
    report, checks = evaluate()
    report[section][key] = value
    assert not policy["assess"](report, checks)["scope_matches"]


@pytest.mark.parametrize(
    "role,epoch,fail_query",
    [
        (False, True, False),
        (True, False, False),
        (True, True, True),
        (True, True, False),
    ],
)
def test_preflight_rolls_back_even_on_failure(monkeypatch, role, epoch, fail_query):
    from unittest.mock import Mock

    observe = runpy.run_path(str(HERE / "preflight.py"))["observe"]
    conn = Mock()
    conn.pgconn.ssl_in_use = True
    conn.info.get_parameters.return_value = {"sslmode": "verify-full"}
    receipt = {"row_version_contract": {"epoch": "e"}, "package_id": "test"}

    def query(sql, *args):
        row = Mock()
        row.fetchone.return_value = (True,)
        if "current_setting" in sql:
            user = "classificator_automatic_executor" if role else "other"
            row.fetchone.return_value = (user, user, "on", "time")
        if "FROM public.words w" in sql and fail_query:
            raise ValueError("read failed")
        return row

    conn.execute.side_effect = query
    monkeypatch.setitem(
        observe.__globals__, "_revision_epoch", lambda c: "e" if epoch else "different"
    )
    args = conn, {"epoch": ["e"]}, receipt, {}, []
    if role and epoch and not fail_query:
        observe(*args)
    else:
        with pytest.raises((AssertionError, ValueError)):
            observe(*args)
    statements = [c.args[0] for c in conn.execute.call_args_list]
    assert statements[0] == "BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY"
    assert statements[-1] == "ROLLBACK"
    assert all(s.startswith(("SET LOCAL", "SELECT")) for s in statements[1:-1])


@pytest.mark.parametrize("bad", [False, True])
def test_bad_tls_refused_before_transaction(bad):
    from unittest.mock import Mock

    observe = runpy.run_path(str(HERE / "preflight.py"))["observe"]
    conn = Mock()
    conn.pgconn.ssl_in_use = bad
    conn.info.get_parameters.return_value = {
        "sslmode": "require" if bad else "verify-full"
    }
    with pytest.raises(AssertionError):
        observe(conn, None, None, None, None)
    conn.execute.assert_not_called()
