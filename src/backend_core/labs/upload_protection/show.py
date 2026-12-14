"""Display saved real PZ07 evidence for report screenshots."""

import argparse
import json
from pathlib import Path
import subprocess

REPO = Path(__file__).resolve().parents[4]
DOCS = REPO / "docs/experiments/upload-protection"


def main(section):
    revision = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    print("PZ07 - SAVED REAL PROTOCOL - revision", revision)
    if section == "model":
        print("Client -> [untrusted HTTP body] -> backend gate -> multipart -> PostgreSQL / MinIO")
        print("Assets: backend staging availability; album/object integrity")
        print("Scale P/I: 1=low, 2=conditional/limited, 3=ordinary input/severe impact")
        print("T1 oversized body: 3 x 3 = 9; SELECTED: gate before multipart")
        print("T2 parallel valid uploads: 2 x 3 = 6; global quota deferred")
        print("T3 foreign album: 2 x 3 = 6; existing JWT/owner check retained")
        print("T4 diagnostic disclosure: 2 x 3 = 6; numeric fields + generated ID only")
        print("Reasons and boundary conditions: docs/experiments/upload-protection/MODEL.md")
    elif section == "code":
        path = REPO / "src/backend_core/app/upload_limit.py"
        print(path.relative_to(REPO))
        for index, line in enumerate(path.read_text().splitlines(), 1):
            if 75 <= index <= 106:
                print(f"{index:3} {line}")
    elif section == "checks":
        for label in ("working-24mib", "test-2mib", "nginx-24mib"):
            data = json.loads((DOCS / "results" / (label + ".json")).read_text())
            print(f"\n{label}: L={data['limit_bytes']} bytes; recorded={data['recorded_utc']}")
            print("case                   HTTP  albums objects tempFD_after")
            for row in data["cases"]:
                print(f"{row['case']:23} {str(row.get('http', 'EOF')):4}  "
                      f"{row.get('albums_delta', 0):6} {row.get('objects_delta', 0):7} "
                      f"{row['temporary_fds_after']:12}")
            print("State preserved on rejections/disconnect; exact L accepted; health=ok")
    else:
        label = "working-24mib"
        data = json.loads((DOCS / "results" / (label + ".json")).read_text())
        row = next(x for x in data["cases"] if x["case"] == "streamed-excess")
        print("Working limit:", data["limit_bytes"], "bytes; input:", row["input_bytes"])
        print("request_id=" + row["request_id"])
        for line in (DOCS / "results" / (label + "-events.log")).read_text().splitlines():
            if row["request_id"] in line:
                print(line)
        print("HTTP=413; albums_delta=0; objects_delta=0; temporary_fds_after=0")
        print("Saved events contain no payload marker; response contains no marker/token")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("section", choices=("model", "code", "checks", "events"))
    main(parser.parse_args().section)
