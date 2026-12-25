"""Collect actual container evidence and verify committed feedback rows."""

import hashlib
import json
import subprocess
import uuid

import httpx

from run import EVIDENCE
from stand import AFTER, BASE, BEFORE, PRIVATE, ROOT


def output(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True).strip()


def main():
    logs = subprocess.run(["docker", "logs", "stylist-diagnosis-pz06-backend-1"],
                          cwd=ROOT, text=True, capture_output=True, check=True)
    lines = [line for line in (logs.stdout + "\n" + logs.stderr).splitlines()
             if "app.request_diagnostics:" in line]
    (EVIDENCE / "diagnostics.log").write_text("\n".join(lines) + "\n", encoding="utf-8")
    code = ("import json,platform,importlib.metadata as m; "
            "print(json.dumps({'python':platform.python_version(),'platform':platform.platform(),"
            "'packages':{p:m.version(p) for p in "
            "['fastapi','starlette','pydantic','SQLAlchemy','asyncpg','minio']}}))")
    environment = json.loads(output("docker", "exec", "stylist-diagnosis-pz06-backend-1",
                                    "python", "-c", code))
    environment["postgres"] = output("docker", "exec", "stylist-diagnosis-pz06-db-1",
                                      "psql", "-U", "lab", "-d", "lab", "-tAc", "SELECT version()")
    environment["health"] = httpx.get(BASE + "/health", timeout=5).json()
    environment["images"] = {name: output("docker", "image", "inspect", name, "--format", "{{.Id}}")
                             for name in ("stylist-backend-release:1.0.1", "stylist-postgres-release:16",
                                          "stylist-minio-release:2025-09-07")}
    environment["source_hashes"] = {}
    for version, revision in (("before", BEFORE), ("after", AFTER)):
        files = ["app/main.py", "app/schemas/feedback.py"]
        if version == "after":
            files.append("app/request_diagnostics.py")
        environment["source_hashes"][version] = {}
        for path in files:
            actual = (PRIVATE / version / "src/backend_core" / path).read_bytes()
            expected = subprocess.check_output(["git", "show", f"{revision}:src/backend_core/{path}"], cwd=ROOT)
            assert actual.replace(b"\r\n", b"\n") == expected.replace(b"\r\n", b"\n"), (
                f"Frozen source differs beyond Windows newlines: {version}/{path}")
            environment["source_hashes"][version][path] = {
                "actual_sha256": hashlib.sha256(actual).hexdigest(),
                "git_blob_sha256": hashlib.sha256(expected).hexdigest(),
                "equal_after_newline_normalization": True,
            }
    normal_rows = []
    after = json.loads((EVIDENCE / "after.json").read_text(encoding="utf-8"))
    for probe in after["cases"]:
        if probe["case"] != "C-normal":
            continue
        row_id = str(uuid.UUID(probe["response"]["id"]))
        query = ("SELECT json_build_object('id', f.id, 'name', f.name, 'email', f.email, "
                 "'comment', f.comment, 'linked_user', u.id IS NOT NULL) "
                 f"FROM feedback f JOIN users u ON u.id=f.user_id WHERE f.id='{row_id}';")
        row = json.loads(output("docker", "exec", "stylist-diagnosis-pz06-db-1", "psql",
                                "-U", "lab", "-d", "lab", "-tAc", query))
        assert (row["name"], row["email"], row["comment"], row["linked_user"]) == (
            "Lab", "lab@example.com", "Useful service", True)
        normal_rows.append(row)
    environment["verified_normal_rows"] = normal_rows
    (EVIDENCE / "environment.json").write_text(json.dumps(environment, indent=2), encoding="utf-8")
    print("Recorded product diagnostics; frozen sources match Git; 3 normal rows verified in PostgreSQL")


if __name__ == "__main__":
    main()
