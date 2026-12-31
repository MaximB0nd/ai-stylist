# Personal quality section — Ivan Shulga

Object: AI Stylist backend_core component, source RC 0302-pz08-shulga-rc2,
package 1.0.2-rc2. Source commit, build and tested archive SHA-256 are recorded
in results/installation.json. Submission evidence is versioned separately from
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

Actual RC2 outcome: the selected seven Python advisories are absent from the
repeat scan, while the MinIO server and remaining unreviewed significant findings
still hold handover. All 12 ingress cases passed. Absolute PZ06 limits passed;
c=4 relative time exceeded 20% in the initial round and the single retained repeat.
This remains a shared-host WARN needing review, not a causal defect claim or an
automatic hosted-CI failure. Both rounds are retained; no passing round is selected.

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
