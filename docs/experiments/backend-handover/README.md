# Backend handover — MDK03.02 PZ08

Personal author: Ivan Shulga. Issue BACK-19 (#165):
https://github.com/MaximB0nd/ai-stylist/issues/165

PLAN.md fixes criteria before measurements. INSTALL.md and QUALITY.md are the
personal handover sections. Source RC tag and submission tag are distinct: the
first identifies the exact application/package sources; the second includes
the later recorded evidence. The package is never changed after its checksum
has been recorded.

Build from clean committed sources identified by the immutable source tag:

```powershell
python deploy/backend/package.py 1.0.2-rc2 dist/pz08-rc2 --source-tag 0302-pz08-shulga-rc2 --build-id <actual-build-id>
```

Extract the resulting tar.gz into the installation directory, independently
compare its SHA-256, then follow deploy/backend/README.md inside the package.
Build logs and the installation protocol distinguish a local build from a
GitHub Actions build; no local result is described as hosted CI.

Run the installed checks and scans:

```powershell
python src/backend_core/labs/handover/run.py installation dist/pz08-rc2
python src/backend_core/labs/handover/run.py protection dist/pz08-rc2
python src/backend_core/labs/handover/run.py performance dist/pz08-rc2
python src/backend_core/labs/handover/scan.py dist/pz08-rc2 --trivy <trivy.exe> --gitleaks <gitleaks.exe> --cache <cache-directory>
```

Trivy DB must be downloaded before the recorded scan; the scan records database
timestamps and exact image IDs. Gitleaks outputs go to an ignored private
directory; the published summary omits values and reviews each known signal.
Review composition findings against actual versions/configuration and record
selected decisions plus all remaining blockers in results/assessment.json.
No severity is silently waived and no unreviewed condition becomes PASS.

Apply the recorded criteria with `python src/backend_core/labs/handover/gate.py`.
Missing files fail execution. An existing FAIL decision remains a completed
release assessment and means transfer is held; it is not disguised as PASS.
Screenshot commands (saved actual evidence, not fresh measurements):

1. `python src/backend_core/labs/handover/show.py package`
2. `python src/backend_core/labs/handover/show.py composition`
3. `python src/backend_core/labs/handover/show.py protection`
4. `python src/backend_core/labs/handover/show.py gate`

Under each figure cite the submission tag and its corresponding raw protocol.
Never display .env, private fixture passwords, JWTs or backup contents.

Reuse sources authored for Shulga's earlier work:
https://github.com/MaximB0nd/ai-stylist/tree/0302-pz05-shulga-v1/deploy/backend
https://github.com/MaximB0nd/ai-stylist/blob/0302-pz06-shulga-v2/docs/experiments/backend-performance/QUALITY_GATE_V2.md
https://github.com/MaximB0nd/ai-stylist/tree/0302-pz07-shulga-v1/docs/experiments/upload-protection

Official scanner documentation:
https://trivy.dev/docs/latest/target/container_image/
https://github.com/gitleaks/gitleaks
