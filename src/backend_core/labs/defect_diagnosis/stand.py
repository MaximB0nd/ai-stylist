"""Run the coursework backend against isolated real PostgreSQL and MinIO."""

import io
import json
from pathlib import Path
import secrets
import subprocess
import sys
import time
from zipfile import ZipFile

import httpx

ROOT = Path(__file__).resolve().parents[4]
PRIVATE = ROOT / ".venv/pz06-diagnosis-private"
PROJECT = "stylist-diagnosis-pz06"
BASE = "http://127.0.0.1:18088"
BEFORE = "422997977b02c4298c2d4a6bdd88e17bf3f32bea"
AFTER = "81b0014e79158d97a2409746fb5b70e6f655ce29"


def command(*args, capture=False):
    return subprocess.run(args, cwd=ROOT, check=True, text=True,
                          stdout=subprocess.PIPE if capture else None).stdout


def compose(*args):
    return command("docker", "compose", "-p", PROJECT, "-f",
                   str(PRIVATE / "compose.json"), *args)


def prepare():
    PRIVATE.mkdir(parents=True, exist_ok=True)
    archive = subprocess.check_output(["git", "archive", "--format=zip", BEFORE,
                                       "src/backend_core"], cwd=ROOT)
    with ZipFile(io.BytesIO(archive)) as source:
        source.extractall(PRIVATE / "before")
    env = PRIVATE / "runtime.env"
    if not env.exists():
        values = {
            "SECRET_KEY": secrets.token_hex(32), "ENVIRONMENT": "development",
            "POSTGRES_SERVER": "db", "POSTGRES_USER": "lab",
            "POSTGRES_PASSWORD": secrets.token_hex(24), "POSTGRES_DB": "lab",
            "MINIO_ENDPOINT": "minio:9000", "MINIO_ACCESS_KEY": "pz06-local",
            "MINIO_SECRET_KEY": secrets.token_hex(24), "MINIO_BUCKET": "lab",
            "MINIO_PUBLIC_ENDPOINT": "127.0.0.1:19088", "MINIO_SECURE": "false",
            "AI_CORE_URL": "http://127.0.0.1:1",
            "AI_CORE_SERVICE_TOKEN": secrets.token_hex(24),
            "AI_CORE_WEBHOOK_SECRET": secrets.token_hex(24),
        }
        env.write_text("\n".join(f"{k}={v}" for k, v in values.items()) + "\n")
    config = {
        "services": {
            "db": {"image": "stylist-postgres-release:16", "env_file": [str(env)],
                   "ports": ["127.0.0.1:54388:5432"],
                   "volumes": ["pg:/var/lib/postgresql/data"],
                   "healthcheck": {"test": ["CMD", "pg_isready", "-U", "lab"],
                                   "interval": "1s", "timeout": "3s", "retries": 30}},
            "minio": {"image": "stylist-minio-release:2025-09-07",
                      "env_file": [str(env)],
                      "environment": {"MINIO_ROOT_USER": "${MINIO_ACCESS_KEY}",
                                      "MINIO_ROOT_PASSWORD": "${MINIO_SECRET_KEY}"},
                      "command": ["server", "/data"], "volumes": ["objects:/data"]},
            "backend": {"image": "stylist-backend-release:1.0.1",
                        "env_file": [str(env)], "ports": ["127.0.0.1:18088:8000"],
                        "volumes": [f"{PRIVATE / 'before/src/backend_core'}:/app:ro"],
                        "depends_on": {"db": {"condition": "service_healthy"},
                                       "minio": {"condition": "service_started"}},
                        "command": ["sh", "-c", "python -m alembic upgrade head && "
                                    "uvicorn app.main:app --host 0.0.0.0 --port 8000 "
                                    "--log-level info"]},
        }, "volumes": {"pg": {}, "objects": {}},
    }
    # Compose interpolates only its environment or explicit --env-file, not env_file.
    values = dict(line.split("=", 1) for line in env.read_text().splitlines())
    config["services"]["minio"]["environment"] = {
        "MINIO_ROOT_USER": values["MINIO_ACCESS_KEY"],
        "MINIO_ROOT_PASSWORD": values["MINIO_SECRET_KEY"],
    }
    (PRIVATE / "compose.json").write_text(json.dumps(config, indent=2))


def up(version):
    config_path = PRIVATE / "compose.json"
    config = json.loads(config_path.read_text())
    source = PRIVATE / f"{version}/src/backend_core"
    config["services"]["backend"]["volumes"] = [f"{source}:/app:ro"]
    config["services"]["backend"]["command"] = [
        "sh", "-c", "python -m alembic upgrade head && python -c "
        "'import logging; logging.basicConfig(level=logging.INFO); "
        "import uvicorn; uvicorn.run(\"app.main:app\", host=\"0.0.0.0\", port=8000)'",
    ]
    config_path.write_text(json.dumps(config, indent=2))
    compose("up", "-d")
    for _ in range(60):
        try:
            if httpx.get(BASE + "/health", timeout=2).status_code == 200:
                print(f"Ready: {version} {BASE}; real PostgreSQL and MinIO")
                return
        except httpx.HTTPError:
            pass
        time.sleep(1)
    raise RuntimeError("The isolated backend did not become healthy")


def freeze_after():
    revision = AFTER
    archive = subprocess.check_output(["git", "archive", "--format=zip", revision,
                                       "src/backend_core"], cwd=ROOT)
    with ZipFile(io.BytesIO(archive)) as source:
        source.extractall(PRIVATE / "after")
    (PRIVATE / "after-revision.txt").write_text(revision)


def trace_before():
    up("before")
    path = PRIVATE / "compose.json"
    config = json.loads(path.read_text())
    config["services"]["backend"]["volumes"].append(
        f"{ROOT / 'src/backend_core/labs/defect_diagnosis'}:/lab:ro")
    config["services"]["backend"]["command"] = ["python", "/lab/trace_server.py"]
    path.write_text(json.dumps(config))
    compose("up", "-d", "--force-recreate", "backend")


if __name__ == "__main__":
    if sys.argv[1] == "prepare":
        prepare()
    elif sys.argv[1] == "freeze-after":
        freeze_after()
    elif sys.argv[1] == "trace":
        trace_before()
    elif sys.argv[1] in ("before", "after"):
        up(sys.argv[1])
    else:
        raise SystemExit("Use prepare, freeze-after, before, trace or after")
