# Personal installation section — Ivan Shulga

Scope: backend_core component, source tag 0302-pz08-shulga-rc3.1,
package version 1.0.2-rc3.1. Exact commit/build/archive SHA-256: results/rc3/installation.json.
The runtime guide is deploy/backend/README.md and is included in the archive.

Use only the extracted package for actual installation. Confirm the outer archive
SHA-256 against the saved build protocol; run verify -> init -> load -> up ->
probe.py initial in that order. On the recorded host use the extracted directory
dist/pz08-rc3-final. Runtime: Docker Linux containers, Compose v2, Python >=3.11 for
maintenance. backend=localhost:18089, S3=localhost:19009; project=stylist-pz08-rc3.
Verify /version against manifest.json and /health=200 with both checks ok.

Run the new checks from the submitted repository version after installation.
First select a separate result/private directory in PowerShell:

```powershell
$env:HANDOVER_RESULTS = (Join-Path (Get-Location) "docs/experiments/backend-handover/results/rc3")
$env:HANDOVER_PRIVATE = (Join-Path (Get-Location) ".venv/handover-private-rc3")
```

```powershell
python src/backend_core/labs/handover/run.py installation dist/pz08-rc3-final
python src/backend_core/labs/handover/run.py protection dist/pz08-rc3-final
python src/backend_core/labs/handover/run.py performance dist/pz08-rc3-final
```

After a relative-time WARN, run one retained repeat with
`python src/backend_core/labs/handover/repeat.py dist/pz08-rc3-final`.
Keep the first round and inspect repeat-quality.json; do not rerun until green.

Protection uses real HTTP, PostgreSQL, MinIO and /proc observations. The auxiliary
client mounts only the probe scripts and result/private directories. The running
backend has no application source bind mounts and its image ID must match the
package manifest. Changing BODY_LIMIT recreates that same installed image.
Working=25165824 bytes; reduced test=2097152. Expected outcomes are in PLAN.md.
Both series restore the 24 MiB working setting in a finally block.

Performance repeats PZ06 against the same seeded real five-PNG album, on a fresh
reference image 1.0.1 and the installed candidate, with equal backend limits and
client code. Load the reference image from the PZ05 package if unavailable.
Image downloads are outside the timed JSON request interval; SHA-256 is checked
after each series. Inside the Docker client, signed URLs are routed to minio:9000
with the original Host header; the host control probe independently downloads
the unchanged public localhost URLs. No application behavior is substituted.

Raw scanner commands, versions, database date and exact-image findings are in
results/rc3/composition.json and the associated SBOM/vulnerability files. Download
the recorded Trivy/Gitleaks versions from their official releases and verify
checksums before use. scan.py accepts explicit executable and DB-cache paths.
Git history scope is all ancestors reachable from the source RC tag. Only the
reviewed value-free history summary is published.

Saved display: `python src/backend_core/labs/handover/show.py package` (or
composition / protection / gate). This displays fixed protocols; it is not a
new scan or HTTP measurement. For a fresh measurement use run.py / scan.py.

Keep .env, fixture.json, .venv/handover-private and backups private. Do not expose
the test ports to the LAN. If Release Gate is FAIL, handover remains held even
when normal installation succeeds. Changes to package contents require a new
source tag/package/hash and affected checks; do not overwrite a published RC.

RC3 storage is PGSTY Silo RELEASE.2026-12-26T00-00-00Z, an independent,
maintained MinIO fork, not a new official MinIO OSS release. Keep an independent
private backup before upgrading. The recorded transition restored RC2 data to
separate stylist-pz08-rc3 volumes; original RC2 volumes were retained. No mixed
version cluster, replication, OIDC/LDAP or encrypted data is claimed tested.
For a clean installation use init and the package's new project/ports. For the
recorded isolated upgrade copy private credentials and fixture, set PROJECT_NAME,
BACKEND_PORT and S3_PORT for the new lab, and restore only to its empty volumes.
Never restore or test against unnamed production volumes.

Record fresh RC3 evidence without overwriting RC1/RC2 snapshots:
set HANDOVER_RESULTS to docs/experiments/backend-handover/results/rc3 and
HANDOVER_PRIVATE to a private, ignored laboratory directory before run.py,
scan.py and gate.py. Use storage_contract_probe.py through the auxiliary client
for the bounded CSV check, then assess_rc3.py. The installed storage binary
hash/version is recorded in storage-runtime.json and compared with verified
vendor provenance. Review all significant raw findings; a fork-specific fixed
finding must keep its original scanner record and its proof.

The RC3 package was revised after review found a restore-isolation issue.
Its final source tag is 0302-pz08-shulga-rc3.1, version 1.0.2-rc3.1; the
initial local RC3 tag and measurements are retained separately. The revised
restore command validates project, ports and database/S3 credentials before
any service stop or data change. It supports backups of that same destination;
a cross-project migration requires a separately controlled copy to empty volumes,
not this overwrite command. A mismatch is an error, never an implicit project switch.
