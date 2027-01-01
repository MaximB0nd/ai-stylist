"""Check an installed PZ08 archive against real PostgreSQL and MinIO."""

import argparse
import hashlib
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.request

LAB = Path(__file__).resolve().parent
REPO = LAB.parents[3]
RESULTS = Path(os.environ.get("HANDOVER_RESULTS", REPO / "docs/experiments/backend-handover/results"))
PRIVATE = Path(os.environ.get("HANDOVER_PRIVATE", REPO / ".venv/handover-private"))


def save(name, value):
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / name).write_text(json.dumps(value, indent=2) + "\n")


def check_install(package):
    sys.path.insert(0, str(package))
    manage = importlib.import_module("manage")
    manage.verify()
    manifest = json.loads((package / "manifest.json").read_text())
    with urllib.request.urlopen(
        manage.backend_url() + "/version", timeout=10
    ) as response:
        version = json.load(response)
    assert version["revision"] == manifest["revision"]
    assert version["version"] == manifest["version"]
    container_id = manage.compose(
        "ps", "-q", "backend", capture_output=True, text=True
    ).stdout.strip()
    info = json.loads(subprocess.check_output(["docker", "inspect", container_id]))[0]
    expected_image = next(v for k, v in manifest["images"].items() if "backend" in k)
    assert info["Image"] == expected_image
    assert all(m["Type"] != "bind" for m in info["Mounts"])
    archive = Path(str(package) + ".tar.gz")
    with archive.open("rb") as stream:
        archive_hash = hashlib.file_digest(stream, "sha256").hexdigest()
    installed = dict(
        manifest=manifest,
        installed_version=version,
        package=str(package),
        archive=archive.name,
        archive_sha256=archive_hash,
        installed_image=info["Image"],
        backend_source_bind_mounts=False,
    )
    save("installation.json", installed)
    return manage, installed


def tools_config(manage, package):
    PRIVATE.mkdir(parents=True, exist_ok=True)
    RESULTS.mkdir(parents=True, exist_ok=True)
    resolved = json.loads(
        manage.compose(
            "config", "--format", "json", capture_output=True, text=True
        ).stdout
    )
    backend = resolved["services"]["backend"]
    client = dict(
        image=backend["image"],
        profiles=["tools"],
        pid="service:backend",
        environment=backend["environment"],
        entrypoint=["python"],
        volumes=[
            f"{LAB.as_posix()}:/lab:ro",
            f"{RESULTS.as_posix()}:/results",
            f"{PRIVATE.as_posix()}:/private",
        ],
    )
    path = PRIVATE / "tools.json"
    path.write_text(json.dumps({"services": {"client": client}}))
    os.chmod(path, 0o600)

    def compose(*args):
        return subprocess.run(
            [
                "docker",
                "compose",
                "-p",
                manage.project_name(),
                "--env-file",
                str(package / "release.env"),
                "--env-file",
                str(package / ".env"),
                "-f",
                str(package / "compose.yaml"),
                "-f",
                str(path),
                *args,
            ],
            check=True,
            capture_output=True,
            text=True,
        )

    return compose


def protection(manage, package, installed):
    client = tools_config(manage, package)
    try:
        for label, limit in (("working-24mib", 25165824), ("test-2mib", 2097152)):
            os.environ["BODY_LIMIT"] = str(limit)
            manage.compose(
                "up",
                "-d",
                "--wait",
                "--wait-timeout",
                "180",
                "--force-recreate",
                "backend",
            )
            output = client(
                "run",
                "--rm",
                "--no-deps",
                "-T",
                "client",
                "/lab/upload_probe.py",
                "--limit",
                str(limit),
                "--label",
                label,
            )
            (RESULTS / (label + ".log")).write_text(output.stdout)
            logs = manage.compose(
                "logs", "--no-color", "backend", capture_output=True, text=True
            ).stdout
            needles_path = PRIVATE / "log-needles.json"
            needles = json.loads(needles_path.read_text())
            assert not any(value in logs for value in needles)
            needles_path.unlink()
            events = [line for line in logs.splitlines() if "code=UPLOAD_" in line]
            result_path = RESULTS / (label + ".json")
            result = json.loads(result_path.read_text())
            for row in result["cases"]:
                if row.get("http") == 413:
                    assert any(
                        row["request_id"] in line and "code=UPLOAD_BODY_LIMIT" in line
                        for line in events
                    )
            result["installed"] = installed
            result["diagnostic_audit"] = dict(
                payload_marker_absent=True,
                bearer_token_absent=True,
                password_absent=True,
                scope="backend log for this series",
            )
            save(label + ".json", result)
            (RESULTS / (label + "-events.log")).write_text("\n".join(events) + "\n")
            print(
                f"{label}: six real cases passed; DB/S3 state and temporary FDs checked",
                flush=True,
            )
    finally:
        os.environ["BODY_LIMIT"] = "25165824"
        manage.compose(
            "up", "-d", "--wait", "--wait-timeout", "180", "--force-recreate", "backend"
        )


def performance(manage, package):
    client = tools_config(manage, package)
    if not (PRIVATE / "fixture.json").exists():
        client(
            "run",
            "--rm",
            "--no-deps",
            "-T",
            "client",
            "/lab/performance_client.py",
            "prepare",
        )
    candidate = next(
        k
        for k in json.loads((package / "manifest.json").read_text())["images"]
        if "backend" in k
    )
    try:
        for variant, image in (
            ("reference", "stylist-backend-release:1.0.1"),
            ("rc", candidate),
        ):
            os.environ["BACKEND_IMAGE"] = image
            for concurrency in (1, 4):
                for repetition in (1, 2, 3):
                    manage.compose(
                        "up",
                        "-d",
                        "--wait",
                        "--wait-timeout",
                        "180",
                        "--force-recreate",
                        "backend",
                    )
                    label = f"{variant}-c{concurrency}-r{repetition}"
                    output = client(
                        "run",
                        "--rm",
                        "--no-deps",
                        "-T",
                        "client",
                        "/lab/performance_client.py",
                        "measure",
                        "--label",
                        label,
                        "--concurrency",
                        str(concurrency),
                    )
                    (RESULTS / (label + ".log")).write_text(output.stdout)
                    result = json.loads((RESULTS / (label + ".json")).read_text())
                    result["image_id"] = json.loads(
                        subprocess.check_output(["docker", "image", "inspect", image])
                    )[0]["Id"]
                    save(label + ".json", result)
                    print(
                        f"{label}: errors={result['errors']} p95={result['p95_ms']:.3f}ms RSS={result['rss_mib']:.2f}MiB",
                        flush=True,
                    )
    finally:
        os.environ["BACKEND_IMAGE"] = candidate
        manage.compose(
            "up", "-d", "--wait", "--wait-timeout", "180", "--force-recreate", "backend"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["installation", "protection", "performance"])
    parser.add_argument("package", type=Path)
    args = parser.parse_args()
    package = args.package.resolve()
    manage, installed = check_install(package)
    if args.action == "protection":
        protection(manage, package, installed)
    elif args.action == "performance":
        performance(manage, package)
    else:
        print(json.dumps(installed, indent=2))
