"""A backup must never silently select another project's resources."""

import importlib.util
from pathlib import Path

import pytest


@pytest.fixture
def release_manage(tmp_path, monkeypatch):
    script = Path(__file__).resolve().parents[3] / "deploy/backend/manage.py"
    spec = importlib.util.spec_from_file_location("tested_release_manage", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "ROOT", tmp_path)
    values = {
        "PROJECT_NAME": "stylist-pz08-rc3",
        "BACKEND_PORT": "18089",
        "S3_PORT": "19009",
        "POSTGRES_PASSWORD": "unit-only-database-password",
        "MINIO_PASSWORD": "unit-only-object-password",
    }
    for name in values:
        monkeypatch.delenv(name, raising=False)
    (tmp_path / ".env").write_text("".join(f"{key}={value}\n" for key, value in values.items()))
    return module, values


@pytest.mark.parametrize("field,value", [
    ("PROJECT_NAME", "stylist-pz08"),
    ("BACKEND_PORT", "18088"),
    ("S3_PORT", "19008"),
    ("POSTGRES_PASSWORD", "different-unit-only-password"),
    ("MINIO_PASSWORD", "different-unit-only-password"),
])
def test_restore_rejects_other_destination_before_any_mutation(release_manage, tmp_path, field, value):
    manage, values = release_manage
    original = (tmp_path / ".env").read_bytes()
    values[field] = value
    backup = tmp_path / "backup.env"
    backup.write_text("".join(f"{key}={item}\n" for key, item in values.items()))
    with pytest.raises(ValueError, match="project, ports or storage credentials"):
        manage.validate_restore_configuration(backup)
    assert (tmp_path / ".env").read_bytes() == original


def test_restore_accepts_matching_destination(release_manage, tmp_path):
    manage, values = release_manage
    backup = tmp_path / "backup.env"
    backup.write_text("".join(f"{key}={value}\n" for key, value in values.items()))
    assert manage.validate_restore_configuration(backup) is None


@pytest.mark.parametrize("where", ["backup", "destination"])
def test_restore_rejects_duplicate_environment_keys(release_manage, tmp_path, where):
    manage, values = release_manage
    backup = tmp_path / "backup.env"
    text = "".join(f"{key}={value}\n" for key, value in values.items())
    backup.write_text(text)
    path = backup if where == "backup" else tmp_path / ".env"
    path.write_text("PROJECT_NAME=stylist-pz08\n" + text)
    with pytest.raises(ValueError, match="Duplicate environment key"):
        manage.validate_restore_configuration(backup)
