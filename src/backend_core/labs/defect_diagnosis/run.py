"""Send identical contract probes through real HTTP; do not mock dependencies."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import secrets
import subprocess
import uuid

import httpx

from stand import BASE, BEFORE, PRIVATE, ROOT

EVIDENCE = ROOT / "docs/experiments/defect-diagnosis/results"
CASES = {
    "A-overflow": ('{"name":"Lab","email":"lab@example.com","comment":1e400}', 422),
    "B-number": ('{"name":"Lab","email":"lab@example.com","comment":42}', 422),
    "C-normal": ('{"name":"Lab","email":"lab@example.com","comment":"Useful service"}', 201),
    "D-negative": ('{"name":"Lab","email":"lab@example.com","comment":-1e400}', 422),
}


def db_count():
    return int(subprocess.check_output([
        "docker", "exec", "stylist-diagnosis-pz06-db-1", "psql", "-U", "lab", "-d", "lab",
        "-tAc", "SELECT count(*) FROM feedback;"], cwd=ROOT, text=True).strip())


def token(client):
    path = PRIVATE / "account.json"
    if path.exists():
        account = json.loads(path.read_text())
        response = client.post("/api/v1/auth/login", json=account)
    else:
        account = {"email": f"lab-{uuid.uuid4().hex}@example.com",
                   "password": secrets.token_urlsafe(24)}
        response = client.post("/api/v1/auth/register", json={"name": "Lab", **account})
        response.raise_for_status()
        path.write_text(json.dumps(account))
    response.raise_for_status()
    return response.json()["access_token"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("version", choices=("before", "after"))
    args = parser.parse_args()
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    revision = BEFORE if args.version == "before" else (PRIVATE / "after-revision.txt").read_text().strip()
    result = {"version": args.version, "revision": revision,
              "utc": datetime.now(timezone.utc).isoformat(), "cases": []}
    print(f"REAL HTTP / PostgreSQL / MinIO; {args.version} revision={revision}")
    with httpx.Client(base_url=BASE, timeout=10) as client:
        client.headers["Authorization"] = "Bearer " + token(client)
        client.headers["Content-Type"] = "application/json"
        for name, (body, expected) in CASES.items():
            for repeat in range(1, 4):
                before = db_count()
                response = client.post("/api/v1/feedback", content=body.encode())
                delta = db_count() - before
                row = {"case": name, "repeat": repeat, "input": body,
                       "sha256": hashlib.sha256(body.encode()).hexdigest(),
                       "expected": expected, "http": response.status_code,
                       "feedback_delta": delta,
                       "request_id": response.headers.get("X-Request-ID"),
                       "response": response.json() if response.status_code != 500 else response.text}
                row["passed"] = row["http"] == expected and delta == int(expected == 201)
                result["cases"].append(row)
                print(f"{name} #{repeat}: expected={expected} actual={row['http']} "
                      f"feedback_delta={delta} pass={row['passed']}")
    path = EVIDENCE / f"{args.version}.json"
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Protocol: {path.relative_to(ROOT)}")
    if args.version == "after":
        assert all(row["passed"] for row in result["cases"]), "Regression failed"


if __name__ == "__main__":
    main()
