"""Build a backend package from committed sources, never from untracked files."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
from datetime import datetime, timezone

REPO = Path(__file__).resolve().parents[2]
POSTGRES = "postgres:16-alpine@sha256:3c5c8892d184f738f4fe282d14ddaa613a38f00f4189d2d94725ebe6f2909ddb"


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def package(version, output, build_id, source_tag):
    if not version or any(
        c not in "0123456789abcdefghijklmnopqrstuvwxyz.-" for c in version
    ):
        raise ValueError("Version must be a Docker-compatible lowercase tag")
    revision = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=REPO, text=True
    ).strip()
    tag_revision = subprocess.check_output(
        ["git", "rev-parse", source_tag + "^{commit}"], cwd=REPO, text=True
    ).strip()
    if tag_revision != revision:
        raise ValueError("Source tag must identify the checked-out commit")
    if subprocess.check_output(
        ["git", "status", "--porcelain", "--untracked-files=normal"], cwd=REPO
    ):
        raise ValueError("Commit the complete handover sources before packaging")
    output.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(prefix="stylist-build-") as temp:
        source = Path(temp)
        archive = source / "source.tar"
        run("git", "archive", "--format=tar", "-o", str(archive), revision, cwd=REPO)
        with tarfile.open(archive) as file:
            file.extractall(source, filter="data")
        backend = f"stylist-pz08-backend:{version}"
        minio = "stylist-pz08-minio:2025-09-07-alpine324"
        run(
            "docker",
            "build",
            "--platform",
            "linux/amd64",
            "-f",
            str(source / "src/backend_core/Dockerfile.release"),
            "--build-arg",
            f"RELEASE_VERSION={version}",
            "--build-arg",
            f"SOURCE_REVISION={revision}",
            "-t",
            backend,
            str(source / "src/backend_core"),
        )
        run(
            "docker",
            "build",
            "--platform",
            "linux/amd64",
            "-f",
            str(source / "docker/minio/Dockerfile.release"),
            "-t",
            minio,
            str(source / "docker/minio"),
        )
        run("docker", "pull", "--platform", "linux/amd64", POSTGRES)
        postgres = "stylist-pz08-postgres:16"
        run("docker", "tag", POSTGRES, postgres)
        for name in ("compose.yaml", "manage.py", "README.md", "probe.py"):
            shutil.copy2(source / "deploy/backend" / name, output / name)
        (output / "release.env").write_text(
            f"BACKEND_IMAGE={backend}\nPOSTGRES_IMAGE={postgres}\nMINIO_IMAGE={minio}\n"
        )
        images = [backend, postgres, minio]
        manifest = {
            "version": version,
            "revision": revision,
            "source_tag": source_tag,
            "build_id": build_id,
            "built_utc": datetime.now(timezone.utc).isoformat(),
            "platform": "linux/amd64",
            "images": {},
        }
        for name in images:
            info = json.loads(
                subprocess.check_output(["docker", "image", "inspect", name])
            )[0]
            manifest["images"][name] = info["Id"]
        run("docker", "save", "-o", str(output / "images.tar"), *images)
        (output / "manifest.json").write_text(json.dumps(manifest, indent=2))
        sums = []
        for file in sorted(output.iterdir()):
            with file.open("rb") as stream:
                sums.append(
                    f"{hashlib.file_digest(stream, 'sha256').hexdigest()}  {file.name}\n"
                )
        (output / "SHA256SUMS").write_text("".join(sums))
    with tarfile.open(str(output) + ".tar.gz", "w:gz") as archive:
        archive.add(output, arcname=output.name)
    archive_path = Path(str(output) + ".tar.gz")
    with archive_path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    Path(str(archive_path) + ".sha256").write_text(f"{digest}  {archive_path.name}\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version")
    parser.add_argument("output", type=Path)
    parser.add_argument("--build-id", required=True)
    parser.add_argument("--source-tag", required=True)
    args = parser.parse_args()
    package(args.version, args.output.resolve(), args.build_id, args.source_tag)
