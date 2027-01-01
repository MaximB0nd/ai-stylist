"""Evaluate recorded RC evidence without treating missing checks as success."""

import json
import os
from pathlib import Path
import statistics
import subprocess

REPO = Path(__file__).resolve().parents[4]
RESULTS = Path(os.environ.get("HANDOVER_RESULTS", REPO / "docs/experiments/backend-handover/results"))


def load(name):
    return json.loads((RESULTS / name).read_text())


def main():
    installed = load("installation.json")
    composition, history, assessment = (
        load("composition.json"),
        load("history.json"),
        load("assessment.json"),
    )
    quality = []
    for concurrency in (1, 4):
        groups = {
            variant: [load(f"{variant}-c{concurrency}-r{r}.json") for r in (1, 2, 3)]
            for variant in ("reference", "rc")
        }
        rows = groups["rc"]
        absolute = all(
            row["completed"] == 200
            and row["errors"] == 0
            and not row["deadline"]
            and row["integrity"]
            and row["health"] == 200
            and row["p95_ms"] <= (250 if concurrency == 1 else 1000)
            and row["rss_mib"] <= (256 if concurrency == 1 else 384)
            for row in rows
        )
        reference_time = statistics.median(row["p95_ms"] for row in groups["reference"])
        candidate_time = statistics.median(row["p95_ms"] for row in rows)
        reference_memory = max(row["rss_mib"] for row in groups["reference"])
        candidate_memory = max(row["rss_mib"] for row in rows)
        quality.append(
            dict(
                concurrency=concurrency,
                absolute_pass=absolute,
                reference_p95_median=reference_time,
                candidate_p95_median=candidate_time,
                reference_rss_max=reference_memory,
                candidate_rss_max=candidate_memory,
                relative_pass=candidate_time <= reference_time * 1.20
                and candidate_memory <= reference_memory * 1.20,
            )
        )
    protection = [load(label + ".json") for label in ("working-24mib", "test-2mib")]
    protection_ok = all(
        p["passed"]
        and len(p["cases"]) == 6
        and all(row["passed"] for row in p["cases"])
        and p["installed"]["archive_sha256"] == installed["archive_sha256"]
        for p in protection
    )
    same_images = composition["manifest"]["images"] == installed["manifest"]["images"]
    tag = installed["manifest"]["source_tag"]
    version = installed["manifest"]["version"]
    personal_sections = []
    for name in ("QUALITY.md", "INSTALL.md"):
        content = subprocess.check_output(
            ["git", "show", f"{tag}:docs/experiments/backend-handover/{name}"],
            cwd=REPO,
        ).decode("utf-8")
        personal_sections.append(tag in content and version in content)
    criteria = [
        dict(
            name="Traceable installed package",
            passed=not installed["backend_source_bind_mounts"],
            evidence="installation.json",
        ),
        dict(
            name="Composition and applicable findings",
            passed=same_images and not assessment["blockers"],
            evidence="composition.json; assessment.json",
        ),
        dict(
            name="History reviewed without published secrets",
            passed=history["open_signals"] == 0,
            evidence="history.json",
        ),
        dict(
            name="Protection in installed RC",
            passed=protection_ok,
            evidence="working-24mib.json; test-2mib.json",
        ),
        dict(
            name="Applicable Quality Gate v2",
            passed=all(q["absolute_pass"] and q["relative_pass"] for q in quality),
            evidence="quality.json",
        ),
        dict(
            name="Version-linked personal sections",
            passed=all(personal_sections),
            evidence="QUALITY.md; INSTALL.md",
        ),
    ]
    quality_ok = all(q["absolute_pass"] and q["relative_pass"] for q in quality)
    if not quality_ok and all(q["absolute_pass"] for q in quality):
        criteria[4]["status"] = "WARN"
        criteria[4]["action"] = (
            "Shared-host relative threshold needs review; this is not an automatic CI block"
        )
        if (RESULTS / "repeat-quality.json").is_file():
            criteria[4]["repeat"] = load("repeat-quality.json")
            criteria[4]["evidence"] += "; repeat-quality.json"
    result = dict(
        source_tag=installed["manifest"]["source_tag"],
        version=installed["manifest"]["version"],
        archive_sha256=installed["archive_sha256"],
        criteria=criteria,
        blockers=assessment["blockers"]
        + (
            []
            if quality_ok
            else [
                "Quality Gate relative-time WARN requires review; absolute limits passed; no causal defect or automatic CI failure is claimed"
            ]
        ),
        decision="PASS"
        if all(c["passed"] for c in criteria)
        else "FAIL - handover held",
        scope="loopback laboratory backend component; no frontend/AI acceptance",
    )
    (RESULTS / "quality.json").write_text(json.dumps(quality, indent=2) + "\n")
    (RESULTS / "release-gate.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
