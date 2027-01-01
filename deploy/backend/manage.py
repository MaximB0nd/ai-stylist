"""Install and back up a packaged backend; Python standard library only."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def read_configuration(path):
    values = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, separator, value = line.partition("=")
        key = key.strip()
        if not separator or not key:
            raise ValueError("Invalid environment configuration line")
        if key in values:
            raise ValueError("Duplicate environment key: " + key)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key] = value
    return values


def setting(name, default):
    value = os.environ.get(name)
    if value is not None:
        return value
    return read_configuration(ROOT / ".env").get(name, default)


def project_name():
    return setting("PROJECT_NAME", "stylist-pz08-rc3")


def backend_url():
    return "http://localhost:" + setting("BACKEND_PORT", "18089")


def validate_restore_configuration(path):
    saved = read_configuration(path)
    read_configuration(ROOT / ".env")
    expected = {
        "PROJECT_NAME": project_name(),
        "BACKEND_PORT": setting("BACKEND_PORT", "18089"),
        "S3_PORT": setting("S3_PORT", "19009"),
        "POSTGRES_PASSWORD": setting("POSTGRES_PASSWORD", None),
        "MINIO_PASSWORD": setting("MINIO_PASSWORD", None),
    }
    # Legacy RC2 backups belong to the old project, never the isolated RC3 lab.
    saved.setdefault("PROJECT_NAME", "stylist-pz08")
    if any(not value or saved.get(name) != value for name, value in expected.items()):
        raise ValueError(
            "Cannot restore a backup with different project, ports or storage credentials"
        )


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def compose(*args, **kwargs):
    return subprocess.run(
        [
            "docker",
            "compose",
            "--project-name",
            project_name(),
            "--env-file",
            str(ROOT / "release.env"),
            "--env-file",
            str(ROOT / ".env"),
            "-f",
            str(ROOT / "compose.yaml"),
            *args,
        ],
        check=True,
        **kwargs,
    )


def verify():
    for line in (ROOT / "SHA256SUMS").read_text().splitlines():
        expected, name = line.split("  ", 1)
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT):
            raise ValueError("Invalid checksum path")
        digest = sha256(path)
        if digest != expected:
            raise ValueError(f"Checksum mismatch: {name}")
    print("Package SHA-256 verified")


def initialize():
    path = ROOT / ".env"
    if path.exists():
        raise ValueError("Configuration already exists; refusing to overwrite")
    names = (
        "SECRET_KEY",
        "POSTGRES_PASSWORD",
        "MINIO_PASSWORD",
        "ADMIN_SECRET_KEY",
        "AI_CORE_SERVICE_TOKEN",
        "AI_CORE_WEBHOOK_SECRET",
    )
    with path.open("x", encoding="utf-8") as file:
        file.write("".join(f"{name}={secrets.token_hex(32)}\n" for name in names))
        file.write("PROJECT_NAME=stylist-pz08-rc3\nBACKEND_PORT=18089\nS3_PORT=19009\nMINIO_PRESIGNED_TTL=3600\n")
    os.chmod(path, 0o600)
    print("Local configuration generated; secrets are not printed")


def backup(destination):
    destination.mkdir(parents=True, exist_ok=False)
    compose("stop", "backend")
    try:
        with (destination / "database.dump").open("wb") as file:
            compose(
                "exec",
                "-T",
                "db",
                "pg_dump",
                "-U",
                "stylist",
                "-d",
                "stylist",
                "-Fc",
                stdout=file,
            )
        compose("stop", "minio")
        try:
            with (destination / "objects.tar").open("wb") as file:
                compose(
                    "run",
                    "--rm",
                    "--no-deps",
                    "--entrypoint",
                    "tar",
                    "minio",
                    "-C",
                    "/data",
                    "-cf",
                    "-",
                    ".",
                    stdout=file,
                )
        finally:
            compose("start", "minio")
        (destination / "config.env").write_bytes((ROOT / ".env").read_bytes())
        os.chmod(destination / "config.env", 0o600)
        checks = {p.name: sha256(p) for p in destination.iterdir()}
        (destination / "checksums.json").write_text(json.dumps(checks, indent=2))
    finally:
        compose("start", "backend")
    print("Consistent database/object/config backup completed")


def restore(source):
    checks = json.loads((source / "checksums.json").read_text())
    for name in ("database.dump", "objects.tar", "config.env"):
        if sha256(source / name) != checks[name]:
            raise ValueError("Backup checksum mismatch")
    validate_restore_configuration(source / "config.env")
    compose("stop", "backend", "minio")
    # This operation is intentionally explicit and restricted to the named lab project.
    with (source / "database.dump").open("rb") as file:
        compose(
            "exec",
            "-T",
            "db",
            "pg_restore",
            "-U",
            "stylist",
            "-d",
            "stylist",
            "--clean",
            "--if-exists",
            "--exit-on-error",
            stdin=file,
        )
    with (source / "objects.tar").open("rb") as file:
        compose(
            "run",
            "--rm",
            "--no-deps",
            "-T",
            "--entrypoint",
            "sh",
            "minio",
            "-c",
            "find /data -mindepth 1 -maxdepth 1 -exec rm -rf {} + && tar -C /data -xf -",
            stdin=file,
        )
    (ROOT / ".env").write_bytes((source / "config.env").read_bytes())
    os.chmod(ROOT / ".env", 0o600)
    compose("up", "-d", "--wait", "--wait-timeout", "180")
    print("Backup restored; compare API records and image SHA-256 separately")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=["verify", "init", "load", "up", "backup", "restore"]
    )
    parser.add_argument("path", nargs="?", type=Path)
    parser.add_argument("--confirm-lab-overwrite", action="store_true")
    args = parser.parse_args()
    if args.action == "verify":
        verify()
    elif args.action == "init":
        initialize()
    elif args.action == "load":
        verify()
        subprocess.run(["docker", "load", "-i", str(ROOT / "images.tar")], check=True)
    elif args.action == "up":
        compose("up", "-d", "--wait", "--wait-timeout", "180")
    elif args.action == "backup":
        backup(args.path.resolve())
    elif args.action == "restore":
        if not args.confirm_lab_overwrite:
            sys.exit("Restore requires --confirm-lab-overwrite")
        restore(args.path.resolve())
