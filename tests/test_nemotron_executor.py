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
