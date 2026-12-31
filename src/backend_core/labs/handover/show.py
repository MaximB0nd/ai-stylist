"""Display saved PZ08 protocols; use run.py and scan.py for fresh checks."""

import argparse
import json
from pathlib import Path

RESULTS = (
    Path(__file__).resolve().parents[4] / "docs/experiments/backend-handover/results"
)


def read(name):
    return json.loads((RESULTS / name).read_text())


def main(section):
    print("MDK03.02 PZ08 - SAVED ACTUAL PACKAGE PROTOCOL")
    installed = read("installation.json")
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
            data = read(label + ".json")
            print(
                f"{label}: limit={data['limit_bytes']}; health={data['health']['status']}"
            )
            for row in data["cases"]:
                print(
                    f"  {row['case']}: bytes={row.get('input_bytes', row.get('received_bytes'))}; HTTP={row.get('http', 'disconnect')}; DB/S3 unchanged={row['state_unchanged']}; tempFD={row['temporary_fds_after']}; PASS={row['passed']}"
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
    main(parser.parse_args().section)
