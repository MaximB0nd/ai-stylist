"""Prepare frozen frontend snapshots for the real browser experiment."""

import argparse
import io
from pathlib import Path
import subprocess
import time
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[4]
PRIVATE = ROOT / ".venv/sofia-pz05-private"
BEFORE = "422997977b02c4298c2d4a6bdd88e17bf3f32bea"
AFTER = "e0db688fcfd16c8fcf8a808b3279580780b76e62"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("version", choices=("before", "after"))
    parser.add_argument("--base-image", default="ai-stylist-frontend:latest")
    args = parser.parse_args()
    revision = BEFORE if args.version == "before" else AFTER
    target = PRIVATE / args.version
    target.mkdir(parents=True, exist_ok=True)
    archive = subprocess.check_output(["git", "archive", "--format=zip", revision, "src/frontend"], cwd=ROOT)
    with ZipFile(io.BytesIO(archive)) as source:
        source.extractall(target)
    frontend = target / "src/frontend"
    (frontend / ".source-revision").write_text(revision[:12], encoding="ascii")
    dockerfile = PRIVATE / f"{args.version}.Dockerfile"
    dockerfile.write_text(f"FROM {args.base_image}\nCOPY . /app\n"
                          'CMD ["/app/.venv/bin/python","-m","uvicorn","main:app",'
                          '"--host","0.0.0.0","--port","5091"]\n')
    image = f"stylist-sofia-pz05-{args.version}"
    subprocess.run(["docker", "build", "-t", image, "-f", str(dockerfile), str(frontend)], check=True)
    name = "stylist-sofia-pz05-frontend" if args.version == "before" else "stylist-sofia-pz05-after"
    port = 15095 if args.version == "before" else 15096
    # These two exact names belong only to this stateless coursework stand.
    if subprocess.run(["docker", "container", "inspect", name], capture_output=True).returncode == 0:
        subprocess.run(["docker", "rm", "-f", name], check=True)
    subprocess.run(["docker", "run", "-d", "--name", name, "-p", f"127.0.0.1:{port}:5091",
                    "-e", "APP_ENV=development", image], check=True)
    for _ in range(40):
        try:
            with urlopen(f"http://127.0.0.1:{port}/privacy", timeout=2) as response:
                if response.status == 200:
                    print(f"Ready: {args.version} {revision} on port {port}")
                    return
        except OSError:
            pass
        time.sleep(1)
    raise RuntimeError("Frontend did not start")


if __name__ == "__main__":
    main()
