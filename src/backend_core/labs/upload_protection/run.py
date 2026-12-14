"""Run PZ07 on separate Docker volumes; credentials stay outside Git."""

import json
import hashlib
import os
from pathlib import Path
import secrets
import subprocess
import time

LAB = Path(__file__).resolve().parent
REPO = LAB.parents[3]
PRIVATE = REPO / ".venv/pz07-private"
RESULTS = REPO / "docs/experiments/upload-protection/results"


def main():
    PRIVATE.mkdir(parents=True, exist_ok=True)
    RESULTS.mkdir(parents=True, exist_ok=True)
    config = PRIVATE / "runtime.env"
    if not config.exists():
        values = dict(ENVIRONMENT="staging", SECRET_KEY=secrets.token_hex(32),
                      POSTGRES_SERVER="db", POSTGRES_USER="stylist", POSTGRES_PASSWORD=secrets.token_hex(24),
                      POSTGRES_DB="stylist", MINIO_ENDPOINT="minio:9000", MINIO_PUBLIC_ENDPOINT="minio:9000",
                      MINIO_ACCESS_KEY="release-admin", MINIO_SECRET_KEY=secrets.token_hex(24),
                      MINIO_BUCKET="stylist-pz07", AI_CORE_URL="http://127.0.0.1:18001",
                      AI_CORE_SERVICE_TOKEN=secrets.token_hex(24), AI_CORE_WEBHOOK_SECRET=secrets.token_hex(24),
                      ADMIN_ENABLED="false")
        config.write_text("".join(f"{key}={value}\n" for key, value in values.items()))
    env = os.environ.copy()
    env.update(dict(line.split("=", 1) for line in config.read_text().splitlines()))
    env.update(PRIVATE_ENV=str(config), PRIVATE_DIR=str(PRIVATE), LAB_DIR=str(LAB), RESULT_DIR=str(RESULTS))
    base = ["docker", "compose", "-p", "stylist-pz07", "-f", str(LAB / "compose.yaml")]

    def compose(*args, capture=False):
        result = subprocess.run(base + list(args), env=env, text=True, capture_output=capture)
        if result.returncode:
            if capture:
                print(result.stdout)
                print(result.stderr)
            result.check_returncode()
        return result.stdout

    compose("build", "backend")
    for label, limit in (("working-24mib", 24 * 1024 * 1024), ("test-2mib", 2 * 1024 * 1024),
                         ("nginx-24mib", 24 * 1024 * 1024)):
        env["BODY_LIMIT"] = str(limit)
        compose("up", "-d", "--wait", "--wait-timeout", "120", "--force-recreate", "backend")
        extra = []
        if label.startswith("nginx"):
            compose("up", "-d", "--force-recreate", "nginx")
            extra = ["--base-url", "http://nginx"]
        output = compose("run", "--rm", "--no-deps", "-T", "client", "--limit", str(limit),
                         "--label", label, *extra, capture=True)
        (RESULTS / (label + ".log")).write_text(output)
        print(output)
        logs = compose("logs", "--no-color", "backend", capture=True)
        events = [line for line in logs.splitlines() if "code=UPLOAD_" in line]
        assert events and not any("PZ07_PRIVATE_PAYLOAD_MARKER" in line for line in events)
        needles = json.loads((PRIVATE / "log-needles.json").read_text())
        assert not any(value in logs for value in needles)
        (PRIVATE / "log-needles.json").unlink()
        result = json.loads((RESULTS / (label + ".json")).read_text())
        for row in result["cases"]:
            if row.get("http") == 413:
                assert any(row["request_id"] in line and "code=UPLOAD_BODY_LIMIT" in line for line in events)
        result["diagnostic_audit"] = dict(payload_marker_absent=True, bearer_token_absent=True,
                                         password_absent=True, checked="backend container log for this series")
        (RESULTS / (label + ".json")).write_text(json.dumps(result, indent=2))
        (RESULTS / (label + "-events.log")).write_text("\n".join(events) + "\n")
    environment = dict(recorded_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                       plan_revision=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
                       docker=subprocess.check_output(["docker", "version", "--format", "{{.Server.Version}}"], text=True).strip(),
                       compose=subprocess.check_output(["docker", "compose", "version", "--short"], text=True).strip())
    environment["source_sha256"] = {
        str(path.relative_to(REPO)).replace("\\", "/"): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (REPO / "src/backend_core/app/upload_limit.py", REPO / "src/backend_core/app/main.py",
                     REPO / "src/backend_core/app/core/config.py", LAB / "probe.py", LAB / "compose.yaml",
                     LAB / "nginx.conf", REPO / "nginx/default.conf")
    }
    environment["image_ids"] = json.loads(subprocess.check_output([
        "docker", "image", "inspect", "stylist-pz07:latest", "--format", "{{json .Id}}",
    ], text=True))
    environment["runtime_versions"] = json.loads(compose("exec", "-T", "backend", "python", "-c",
        "import sys,json,importlib.metadata as m; print(json.dumps({'python':sys.version.split()[0],"
        "'fastapi':m.version('fastapi'),'starlette':m.version('starlette'),'uvicorn':m.version('uvicorn'),"
        "'sqlalchemy':m.version('sqlalchemy'),'minio':m.version('minio')}))", capture=True))
    (RESULTS / "environment.json").write_text(json.dumps(environment, indent=2))
    print("Real PostgreSQL/MinIO checks complete; working 24 MiB limit restored")


if __name__ == "__main__":
    main()
