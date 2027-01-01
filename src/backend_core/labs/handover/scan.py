"""Record actual-image composition and safely summarized Git-history signals."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
from datetime import datetime, timezone

LAB = Path(__file__).resolve().parent
REPO = LAB.parents[3]
RESULTS = Path(os.environ.get("HANDOVER_RESULTS", REPO / "docs/experiments/backend-handover/results"))
PRIVATE = Path(os.environ.get("HANDOVER_PRIVATE", REPO / ".venv/handover-private"))


def main(package, trivy, gitleaks, cache):
    RESULTS.mkdir(parents=True, exist_ok=True)
    PRIVATE.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((package / "manifest.json").read_text())
    command = [
        str(trivy),
        "image",
        "--cache-dir",
        str(cache),
        "--skip-db-update",
        "--no-progress",
    ]
    composition = dict(
        recorded_utc=datetime.now(timezone.utc).isoformat(),
        manifest=manifest,
        tool=subprocess.check_output([str(trivy), "--version"], text=True),
        database=json.loads((cache / "db/metadata.json").read_text()),
        images=[],
    )
    for image, expected in manifest["images"].items():
        info = json.loads(
            subprocess.check_output(["docker", "image", "inspect", image])
        )[0]
        assert info["Id"] == expected
        name = (
            "backend"
            if "backend" in image
            else "minio"
            if "minio" in image
            else "postgres"
        )
        sbom_path = RESULTS / (name + ".cdx.json")
        report_path = RESULTS / (name + "-vulnerabilities.json")
        subprocess.run(
            command + ["--format", "cyclonedx", "--output", str(sbom_path), image],
            check=True,
        )
        subprocess.run(
            command
            + [
                "--scanners",
                "vuln",
                "--format",
                "json",
                "--output",
                str(report_path),
                image,
            ],
            check=True,
        )
        report = json.loads(report_path.read_text())
        findings = [
            v
            for result in report.get("Results", [])
            for v in result.get("Vulnerabilities") or []
        ]
        composition["images"].append(
            dict(
                image=image,
                image_id=expected,
                components=len(json.loads(sbom_path.read_text()).get("components", [])),
                counts=dict(Counter(v["Severity"] for v in findings)),
                sbom=sbom_path.name,
                report=report_path.name,
                sbom_command=command
                + ["--format", "cyclonedx", "--output", str(sbom_path), image],
                scan_command=command
                + [
                    "--scanners",
                    "vuln",
                    "--format",
                    "json",
                    "--output",
                    str(report_path),
                    image,
                ],
            )
        )
    (RESULTS / "composition.json").write_text(json.dumps(composition, indent=2) + "\n")

    tag = manifest["source_tag"]
    assert (
        subprocess.check_output(
            ["git", "rev-parse", tag + "^{commit}"], cwd=REPO, text=True
        ).strip()
        == manifest["revision"]
    )
    raw_path = PRIVATE / "history-redacted.json"
    log_path = PRIVATE / "history.log"
    args = [
        str(gitleaks),
        "git",
        "--redact=100",
        "--no-banner",
        "--log-opts=" + tag,
        "--report-format",
        "json",
        "--report-path",
        str(raw_path),
        "--exit-code",
        "0",
        str(REPO),
    ]
    with log_path.open("w") as stream:
        subprocess.run(args, check=True, stdout=stream, stderr=stream)
    raw = json.loads(raw_path.read_text(encoding="utf-8-sig"))
    signals = []
    for finding in raw:
        disposition, rationale = (
            "OPEN",
            "Needs individual review; no automatic exclusion",
        )
        if (
            finding["Commit"] == "eabc0b353700a308a8769067c68496ea498f675a"
            and finding["File"]
            in (
                "src/backend_core/contracts_doc/LOGIN.md",
                "src/backend_core/contracts_doc/REGISTRATION.md",
            )
            and finding["StartLine"] == 25
        ):
            disposition, rationale = (
                "NON_SECRET",
                "Documentation access_token contains an ellipsis and is not a complete JWT",
            )
        elif (
            finding["Commit"] == "9f1d593fc919bb9036a3abc493cbb22054299cee"
            and finding["File"] == "src/frontend/public/js/vendor/pp-reactive-v2.min.js"
            and finding["RuleID"] == "generic-api-key"
        ):
            disposition, rationale = (
                "NON_SECRET",
                "Generic rule matched a minified JavaScript expression without a credential string literal",
            )
        elif (
            finding["Commit"] == "1e7d1d671591ed114001e09c39683c3b5ca023f3"
            and finding["File"]
            == "docs/experiments/backend-handover/results/rc1/backend-vulnerabilities.json"
            and finding["StartLine"] in (66, 199)
        ):
            disposition, rationale = (
                "NON_SECRET",
                "Public 40-hex GPG fingerprint in Python base-image metadata; not private key material",
            )
        signals.append(
            dict(
                file=finding["File"],
                commit=finding["Commit"],
                line=finding["StartLine"],
                rule=finding["RuleID"],
                disposition=disposition,
                rationale=rationale,
            )
        )
    history = dict(
        tool=subprocess.check_output([str(gitleaks), "version"], text=True).strip(),
        source_tag=tag,
        tip=manifest["revision"],
        commits=int(
            subprocess.check_output(["git", "rev-list", "--count", tag], cwd=REPO)
        ),
        range="all ancestors reachable from " + tag,
        command=args,
        signals=signals,
        raw_values_published=False,
        open_signals=sum(s["disposition"] == "OPEN" for s in signals),
    )
    (RESULTS / "history.json").write_text(json.dumps(history, indent=2) + "\n")
    print(
        json.dumps(
            {
                "images": composition["images"],
                "history_signals": len(signals),
                "open_history_signals": history["open_signals"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("--trivy", type=Path, required=True)
    parser.add_argument("--gitleaks", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    args = parser.parse_args()
    main(
        args.package.resolve(),
        args.trivy.resolve(),
        args.gitleaks.resolve(),
        args.cache.resolve(),
    )
