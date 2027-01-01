# Personal quality section — Ivan Shulga

Object: AI Stylist backend_core component, source RC 0302-pz08-shulga-rc3.1,
package 1.0.2-rc3.1. Source commit, build and tested archive SHA-256 are recorded
in results/rc3/installation.json. Submission evidence is versioned separately from
the immutable source RC. No old protocol is presented as a fresh run.

Requirements: R1 actual-image composition/known advisories and stated Git history;
R2 installed PZ07 upload protection; R3 traceable Release Gate and handover bundle.
PZ06 applicable absolute and relative criteria are retained in PLAN.md.

Evidence: composition.json plus three CycloneDX SBOMs and three raw scanner
reports; history.json without credential values; working-24mib.json and
test-2mib.json plus correlated events; twelve fresh request/RSS series; quality.json
and release-gate.json. Functional test outcomes are recorded separately and
do not replace actual installation or DB/S3 checks.

Decision is computed from the recorded candidate evidence. Significant applicable
or unresolved composition findings block transfer. A severity alone does not
prove reachability: the assessment must distinguish included versions, actual
configuration and missing preconditions. Unsupported base OS coverage is an
explicit limitation. Every omitted assessment stays open rather than becoming
a false PASS. History findings require review even when they are examples.

Historical RC1/RC2 outcomes remain FAIL in their frozen snapshots. RC3 outcomes
are calculated only after the actual archived-package checks, in results/rc3.
RC3 uses PGSTY Silo RELEASE.2026-12-26T00-00-00Z, a maintained MinIO fork with
an explicit upstream/fork applicability assessment, rather than calling a
scanner's recognition of a fork module proof of a vulnerable installed path.
Any raw HIGH/CRITICAL signal without completed evidence still blocks transfer.
The original absolute/relative thresholds and retained-repeat rule are unchanged.

Installation/normal API/protection success proves only the stated laboratory
properties. It does not erase a dependency finding. General availability,
simultaneous uploads, slow senders, public TLS deployment, browser/frontend
behavior and actual AI results are outside this personal acceptance scope.
Before a later release, update/replace affected components and repeat the
applicable scans and installed-package checks on a new immutable candidate.

RC2 remediation: core JWT now uses the PyJWT library already used by the admin
module; python-jose, ecdsa and rsa are removed from the runtime lock. Existing
auth/album/generation tests remain unchanged and issue legacy tokens using a
test-only python-jose dependency, checking interoperability with the new decoder. dnspython is pinned to 2.9.2 and pyasn1 to 0.6.5.
The MinIO binary version/checksum is unchanged but its Alpine base moves from
unsupported 3.20 to pinned supported 3.24. These changes do not assert that all
MinIO server findings are fixed; remaining vendor findings still block transfer.

RC3 remediation: a pinned Python 3.12 Alpine 3.24 image with updated runtime
packages; PostgreSQL 16 Alpine 3.24 with updated OS packages and official gosu
1.20 rebuilt from checksum-verified sources on Go 1.27.5; checksum-verified
Silo 20261226. Three-image SBOMs and reports remain complete. The raw Silo
CVE-2026-39414 signal requires both included vendor fixes, installed binary
identity and a real bounded-record result; no scanner exclusion is configured.
The album service retains owner checks and sequential failure behavior while
performing all signing/DTO assembly in one worker handoff per album. Existing
functional tests and real HTTP/S3 measurements verify its behavior.

The RC3 package was revised after review found a restore-isolation issue.
Its final source tag is 0302-pz08-shulga-rc3.1, version 1.0.2-rc3.1; the
initial local RC3 tag and measurements are retained separately. The revised
restore command validates project, ports and database/S3 credentials before
any service stop or data change. It supports backups of that same destination;
a cross-project migration requires a separately controlled copy to empty volumes,
not this overwrite command. A mismatch is an error, never an implicit project switch.
