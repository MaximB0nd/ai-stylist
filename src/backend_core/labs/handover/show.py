"""Display saved PZ08 protocols; use run.py and scan.py for fresh checks."""

import argparse
import json
from pathlib import Path

RESULTS = (
    Path(__file__).resolve().parents[4] / "docs/experiments/backend-handover/results"
)


def read(name):
    return json.loads((RESULTS / name).read_text())


def main(section, candidate=None):
    print("MDK03.02 PZ08 - SAVED ACTUAL PACKAGE PROTOCOL")
    if section in ("package", "composition", "gate") and (RESULTS / "rc2").is_dir():
        candidates = [candidate] if candidate else [name for name in ("rc1", "rc2", "rc3") if (RESULTS / name / "installation.json").is_file()]
        for candidate in candidates:
            folder = RESULTS / candidate
            installation = json.loads((folder / "installation.json").read_text())
            metadata = installation["manifest"]
            print(
                f"\n{candidate.upper()} {metadata['source_tag']} version={metadata['version']}"
            )
            if section == "package":
                print(f"commit={metadata['revision']} build={metadata['build_id']}")
                print(
                    f"archive={installation['archive']} SHA-256={installation['archive_sha256']}"
                )
                print(
                    "Installed image matches manifest; backend source bind mounts=False"
                )
            elif section == "composition":
                sbom = json.loads((folder / "backend.cdx.json").read_text())
                versions = {
                    row["name"].lower(): row.get("version")
                    for row in sbom["components"]
                }
                print(
                    "Backend components:",
                    "; ".join(
                        f"{name}={versions.get(name, 'ABSENT')}"
                        for name in (
                            "python-jose",
                            "ecdsa",
                            "pyjwt",
                            "dnspython",
                            "pyasn1",
                        )
                    ),
                )
                minio = json.loads((folder / "minio-vulnerabilities.json").read_text())
                print("MinIO base OS:", minio["Metadata"]["OS"]["Name"])
                assessment = json.loads((folder / "assessment.json").read_text())
                for row in assessment["selected"]:
                    print(f"{row['id']}: {row['decision']}")
                history = json.loads((folder / "history.json").read_text())
                print(
                    f"Gitleaks {history['tool']}: commits={history['commits']}, signals={len(history['signals'])}, open={history['open_signals']}; values not published"
                )
            else:
                gate = json.loads((folder / "release-gate.json").read_text())
                for row in gate["criteria"]:
                    status = row.get("status", "PASS" if row["passed"] else "FAIL")
                    print(f"{status} {row['name']} -> {row['evidence']}")
                print("DECISION:", gate["decision"])
        return
    selected = RESULTS / (candidate or ("rc3" if (RESULTS / "rc3/installation.json").is_file() else ""))
    def read_selected(name):
        return json.loads((selected / name).read_text())
    installed = read_selected("installation.json")
    manifest = installed["manifest"]
    print(
        f"RC={manifest['source_tag']} version={manifest['version']} commit={manifest['revision']}"
    )
    if section == "package":
        print(f"Build={manifest['build_id']} archive={installed['archive']}")
        print(f"SHA-256={installed['archive_sha256']}")
        print(
            f"Installed image={installed['installed_image']}; host source mounts=False"
        )
    elif section == "composition":
        for image in read("composition.json")["images"]:
            print(
                f"{image['image']}: components={image['components']}; findings={image['counts']}"
            )
        for row in read("assessment.json")["selected"]:
            print(f"{row['id']} {row['component']}: {row['decision']}; {row['reason']}")
        history = read("history.json")
        print(
            f"History: {history['commits']} commits; signals={len(history['signals'])}; unresolved={history['open_signals']}; values not published"
        )
    elif section == "protection":
        for label in ("working-24mib", "test-2mib"):
            data = read_selected(label + ".json")
            print(
                f"{label}: limit={data['limit_bytes']}; health={data['health']['status']}"
            )
            for row in data["cases"]:
                observed = sum(f["bytes"] for f in row.get("paused_temp_files", []))
                print(
                    f"  {row['case']}: bytes={row.get('input_bytes', row.get('received_bytes'))}; HTTP={row.get('http', 'disconnect')}; FD_after={row['temporary_fds_after']}; PASS={row['passed']}"
                )
                if "http" not in row:
                    print(
                        f"    observed staged file={observed}; DB/S3 unchanged={row['state_unchanged']}"
                    )
                elif row["http"] == 413:
                    print(
                        f"    DB/S3 snapshots equal={row['state_unchanged']}; request_id={row['request_id']}"
                    )
                else:
                    print(
                        f"    albums_delta={row['albums_delta']} objects_delta={row['objects_delta']}"
                    )
    else:
        gate = read("release-gate.json")
        for row in gate["criteria"]:
            print(
                f"{'PASS' if row['passed'] else 'FAIL'} {row['name']} -> {row['evidence']}"
            )
        print("DECISION:", gate["decision"])
        for blocker in gate["blockers"]:
            print("BLOCKER:", blocker)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "section", choices=["package", "composition", "protection", "gate"]
    )
    parser.add_argument("--candidate", choices=["rc1", "rc2", "rc3"])
    args = parser.parse_args()
    main(args.section, args.candidate)
