"""Perform one retained c=4 repeat after the shared-host relative-time WARN."""

import argparse
import json
import os
from pathlib import Path
import statistics

import run


def main(package):
    manage, installed = run.check_install(package)
    client = run.tools_config(manage, package)
    candidate = next(k for k in installed["manifest"]["images"] if "backend" in k)
    try:
        for variant, image in (
            ("reference", "stylist-backend-release:1.0.1"),
            ("rc", candidate),
        ):
            os.environ["BACKEND_IMAGE"] = image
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
                label = f"repeat-{variant}-c4-r{repetition}"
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
                    "4",
                )
                (run.RESULTS / (label + ".log")).write_text(output.stdout)
    finally:
        os.environ["BACKEND_IMAGE"] = candidate
        manage.compose(
            "up", "-d", "--wait", "--wait-timeout", "180", "--force-recreate", "backend"
        )
    groups = {
        v: [
            json.loads((run.RESULTS / f"repeat-{v}-c4-r{r}.json").read_text())
            for r in (1, 2, 3)
        ]
        for v in ("reference", "rc")
    }
    old = statistics.median(r["p95_ms"] for r in groups["reference"])
    new = statistics.median(r["p95_ms"] for r in groups["rc"])
    record = dict(
        reference_median_p95=old,
        candidate_median_p95=new,
        relative_change_percent=(new / old - 1) * 100,
        relative_pass=new <= old * 1.2,
        absolute_pass=all(
            r["completed"] == 200
            and r["errors"] == 0
            and r["integrity"]
            and r["health"] == 200
            and r["p95_ms"] <= 1000
            and r["rss_mib"] <= 384
            for r in groups["rc"]
        ),
        policy="One repeat after initial WARN; retain both rounds; no cherry-picking or causal speedup claim",
    )
    run.save("repeat-quality.json", record)
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    main(parser.parse_args().package.resolve())
