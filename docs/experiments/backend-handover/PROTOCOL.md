# Recorded handover outcome

Recorded on 2026-12-31. Personal author: Ivan Shulga, BACK-19 (#165).
Source RC1: 0302-pz08-shulga-rc1, commit 93383308da95c969578af3f4617f64c14c8904c0.
Source RC2: 0302-pz08-shulga-rc2, commit 4bee9ffaaaf8cfc189b38099b7c97d87bc851fec.
Submission tag: 0302-pz08-shulga-v1. These are local tags; no hosted CI or
GitHub publication of this work is claimed.

## Package identity and installation

RC1: local-20261231-rc1, pz08-rc1.tar.gz,
SHA-256 6213a5fed9108e2eee344ee1765244503998448e7c550e4ab8674d92739e0440.
RC2: local-20261231-rc2, pz08-rc2.tar.gz,
SHA-256 678fc9857ed0a2e851bb010d2b21810dfb9ca70e5c13f55717890128d165ce9c.

Both archives were independently hashed and extracted for the actual installation.
RC1 used verify -> init -> load -> up -> initial on new dedicated volumes.
RC2 used verify/load/up/check with the previous private configuration and fixture.
Image identity, /version and absence of backend host source bind mounts matched
the respective manifests. The RC1 token remained accepted after the RC2 update;
the configuration hash, album ID and five real PNG hashes were retained.

## Composition and history

Trivy 0.77.0, DB updated 2026-12-31 07:08 UTC, scanned the three exact images of
each package. Raw CycloneDX and vulnerability reports are in results/rc1 and rc2.
Seven selected Python advisories are absent in RC2: affected JWT dependencies
were removed, dnspython/pyasn1 patched. MinIO base OS changed from EOL Alpine
3.20.10 to supported 3.24.4. The server binary itself did not change; significant
server and remaining unreviewed OS/Go findings still hold transfer. No exploit
or cryptanalytic experiment was performed.

Gitleaks 8.30.1 reviewed 63/65 commits through the source tags. Three RC1 signals
were incomplete documentation token examples and a minified JavaScript expression.
Two additional RC2 signals were public GPG fingerprints in base-image metadata,
not private keys. Only the value-free decisions are published in history.json.
The result is limited to the recorded ranges/tool rules.

## Installed protection and quality

Each candidate passed 12 actual ingress cases: six at the inclusive 24 MiB working
limit and six at 2 MiB. Real PostgreSQL, MinIO, HTTP and /proc observations were
used. Rejection/disconnect preserved DB/S3 snapshots and left no upload FD.
Normal cases added an album and two decoded source PNGs. No AI result is claimed.
The previous Nginx path was not part of this three-image installed package.

Both source versions: 331 passed, 5 live-DB tests skipped in the local unit setup;
Ruff passed. Independent actual-service probes supplement, not replace, those tests.
Each candidate/reference comparison has three 200-request series per c=1/4,
20 warm-ups, fresh backend per series and identical seeded five-PNG album.
Absolute limits passed. RC2 c=4 relative time produced WARN (+46.807%); the single
retained repeat also exceeded 20% (+53.714%). No round was discarded. This is
not a causal defect claim or an automatic hosted-CI failure; review is required.

## Decision

RC1: FAIL — composition blockers.
RC2: FAIL — remaining MinIO/composition blockers; relative-time WARN needs review.
The package can install and its ingress measure can pass while handover is held.
Public hosting, frontend and actual AI generation are outside this acceptance.
Changing a package requires a new tag/hash and affected checks. Personal sections:
QUALITY.md and INSTALL.md. The accompanying DOCX retains four screenshot slots;
show.py displays these fixed protocols rather than performing new checks.
