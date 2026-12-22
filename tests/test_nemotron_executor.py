import pytest

from classificator import nemotron_executor as executor


def test_resealed_package_rejected_before_connection(tmp_path):
    (tmp_path / "manifest.json").write_text("{}")
    with pytest.raises(ValueError, match="manifest"):
        executor.run(tmp_path, tmp_path / "snapshot.csv", tmp_path / "out")


@pytest.mark.parametrize("action", ["apply", "rollback", "force"])
def test_writes_require_explicit_confirmation(tmp_path, action):
    with pytest.raises(ValueError, match="confirmation"):
        executor.run(
            tmp_path, tmp_path / "snapshot.csv", tmp_path / "out", action=action
        )


@pytest.mark.parametrize("action", ["apply", "rollback"])
def test_policy_acceptance_alone_never_enables_production(tmp_path, action):
    from classificator.nemotron_production import run_production

    with pytest.raises(ValueError, match="authorization"):
        run_production(
            tmp_path, tmp_path / "out", action=action, confirm_package=executor.PACKAGE
        )


def test_untrusted_deployment_data_rejected_offline(tmp_path):
    from classificator.nemotron_production import run_production

    capture = tmp_path / "automatic-installation-2026-11-07"
    capture.mkdir()
    (capture / "capture.json").write_text("{}")
    with pytest.raises(ValueError, match="capture.json"):
        run_production(tmp_path, tmp_path / "audit")
