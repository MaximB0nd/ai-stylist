"""Assess exact RC3 scan findings without hiding the raw scanner result."""

import json
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
RESULTS = Path(os.environ.get("HANDOVER_RESULTS", REPO / "docs/experiments/backend-handover/results/rc3"))


def load(name):
    return json.loads((RESULTS / name).read_text())


def main():
    composition = load("composition.json")
    provenance = load("silo-provenance.json")
    runtime = load("storage-runtime.json")
    contract = load("storage-contract.json")
    proof = (
        provenance["source_revision"] == "a5b4d63c3efe730caec33d0293b0bcc2d9197385"
        and runtime["binary_sha256"] == provenance["binary_sha256"]
        and len(provenance["select_fix_ancestry"]) == 2
        and all(row["included"] for row in provenance["select_fix_ancestry"])
        and contract["passed"] and contract["temporary_objects_removed"]
        and any(row["actual"] == "OverMaxRecordSize" and row["passed"] for row in contract["cases"])
    )
    selected, blockers = [], []
    for image in composition["images"]:
        report = load(image["report"])
        if report.get("Metadata", {}).get("OS", {}).get("EOSL"):
            blockers.append(image["image"] + ": unsupported runtime OS")
        for result in report.get("Results", []):
            for finding in result.get("Vulnerabilities") or []:
                if finding["Severity"] not in ("HIGH", "CRITICAL"):
                    continue
                fixed_fork = (
                    "minio" in image["image"] and finding["VulnerabilityID"] == "CVE-2026-39414"
                    and finding["PkgName"] == "github.com/minio/minio"
                    and finding["InstalledVersion"] == "v0.0.0-20261225171949-a5b4d63c3efe"
                    and proof
                )
                selected.append({
                    "id": finding["VulnerabilityID"], "component": finding["PkgName"],
                    "version": finding["InstalledVersion"], "image": image["image"],
                    "decision": "FIXED_IN_FORK" if fixed_fork else "BLOCK",
                    "reason": ("The scanner retains an upstream MinIO advisory for the fork module. "
                               "Both vendor fixes are ancestors of the verified release; the installed "
                               "binary SHA-256 matches and the real bounded CSV check passes. "
                               "The raw HIGH finding is retained, not ignored."
                               if fixed_fork else "Significant finding has no completed applicability proof."),
                    "source": provenance["security_ledger"] if fixed_fork else finding.get("PrimaryURL"),
                    "evidence": ["silo-provenance.json", "storage-runtime.json", "storage-contract.json"] if fixed_fork else [],
                })
                if not fixed_fork:
                    blockers.append(image["image"] + ": " + finding["VulnerabilityID"])
    if not proof:
        blockers.append("Missing verified Silo source/runtime/record-boundary evidence")
    result = {
        "selected": selected, "blockers": blockers,
        "unreviewed_findings_remain": bool(blockers),
        "scope": "All raw HIGH/CRITICAL findings in the exact three RC3 images; lower-severity findings remain disclosed.",
        "scanner_ignore_rules": False,
        "fixed_by_updates": "Backend runtime base, PostgreSQL runtime packages and gosu Go toolchain; maintained Silo release.",
        "residual_risks": ["Single-node loopback lab only", "No public deployment, frontend or actual AI acceptance", "Silo replication and notification limitations are outside the configured feature set"],
    }
    (RESULTS / "assessment.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
