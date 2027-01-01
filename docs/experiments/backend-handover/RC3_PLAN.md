# RC3 implementation and verification plan

**Goal:** produce a new, honestly evaluated backend RC and update the PZ08 report
from its real installed-package evidence. RC1/RC2 tags and snapshots stay immutable.

**Architecture:** keep FastAPI, PostgreSQL 16, MinIO SDK and S3 object layout.
Replace the discontinued MinIO OSS binary with the maintained PGSTY Silo fork,
pinning its 2026-12-26 release and archive checksum. Update supported runtime
images and inspect every remaining HIGH/CRITICAL finding. Reduce album signing
overhead only after reproducing it. Use a separate RC3 project and copies/backups
of laboratory data; preserve original volumes and credentials privately.

**Spec:** PZ08 methodical instructions, sections 4.1–4.4 and mandatory R1–R3;
existing PLAN.md and the frozen PZ06 Quality Gate v2.

## Constraints

- Continue issue BACK-19 (#165) on BACK-19/0; preserve unrelated root worktree files.
- Source RC tag 0302-pz08-shulga-rc3; version 1.0.2-rc3; submission v2.
- Real PostgreSQL, S3, HTTP, image hashes and temporary-file observations.
- Same 24 MiB/2 MiB protection scenarios; same absolute and 20% relative gates.
- No scanner ignore list, fabricated PASS, discarded measurement or fake AI server.
- Any residual finding needs an individual, evidence-linked applicability decision.
- Keep secrets, fixtures and backups outside Git and release assets.
- Retain RC1/RC2 report results. Replace conclusions only with verified RC3 results.

## Work and checks

- [ ] Inspect vendor release/checksum/security notes; patch supported base images.
- [ ] Diagnose album response overhead; add focused regression, observe failure,
      implement the smallest fix and run existing album/security tests.
- [ ] Build exploratory images, scan exact image IDs, review outstanding findings.
- [ ] Finish source/installation/quality sections; run configured Ruff and pytest.
- [ ] Commit sources and create the new RC3 source tag; build from that commit.
- [ ] Hash/archive, install the extracted package on dedicated laboratory volumes;
      verify version, manifest IDs, health, old album and five PNG hashes.
- [ ] Run all 12 real protection cases and correlate safe diagnostic events.
- [ ] Run three retained 200-request reference/candidate series at c=1 and c=4;
      one retained repeat if the existing shared-host policy requires it.
- [ ] Generate actual-image SBOMs, vulnerabilities and redacted Git-history summary;
      evaluate Release Gate without changing the acceptance thresholds.
- [ ] Review the complete branch, publish safe evidence/package under a new tag,
      and update the existing DOCX including its tables, figures and full URLs.
- [ ] Render and inspect every page; preserve user cover/layout and old screenshots;
      provide genuine RC3 screenshot material and the updated report.

## Review focus

- Existing S3 data must be copied/backed up before any new server opens it.
- Optional Silo replication/notification differences cannot be silently waived.
- Signing must still enforce ownership and return no partial DTO on failure.
- Full ingress size includes multipart framing and the ignored padding part.
- A zero scanner result is not proof of total security; PASS is scoped to the lab.

## Ledger

- 2027-01-01: issue #165 verified open and in scope; BACK-19/0 clean at start.
- Vendor MinIO OSS line is archived; the current Silo release includes maintained
  fixes. AIStor needs a separate license, so it is not silently substituted.
- No changes to the historical RC1/RC2 evidence or to acceptance thresholds.

- Preliminary actual-image scans: backend has no HIGH/CRITICAL; rebuilding the
  PostgreSQL gosu helper on Go 1.27.5 removes its old-toolchain findings. A first
  su-exec replacement was abandoned because scanner layer handling retained
  the deleted Go package metadata; the final source keeps standard gosu semantics.
- Silo's only preliminary HIGH is upstream CVE-2026-39414. Both published fixes
  are verified ancestors of the exact source revision; real small CSV select and
  a 1,048,641-byte record return success and OverMaxRecordSize, respectively.
- Real RC2 data were restored to distinct RC3 volumes. Old album/five PNG hashes
  and owner/admin access checks pass. The original project/volumes are intact.
- Recorded RC2 performance gate is the existing failing criterion; its aggregate
  profile confirms five executor handoffs for each five-photo album. The batched
  implementation retains the unchanged contract tests: 60 focused tests passed,
  then 331 passed / 5 skipped locally. No synthetic timing expectation was added.

- Review found a real restore isolation defect: replacing .env could redirect
  subsequent Compose calls to the backup source project. Six new configuration
  regressions failed before validation existed and passed after the early guard.
- Ruling: preserve the first local 0302-pz08-shulga-rc3 tag/archived measurements;
  use source tag 0302-pz08-shulga-rc3.1 and package version 1.0.2-rc3.1 for the
  final revised RC3. No existing tag or recorded measurement is rewritten.
- Final archive name: pz08-rc3-final.tar.gz; fresh final checks remain in results/rc3.
  The initial package's complete measurements move to results/rc3-initial.

- Duplicate-key restore regressions exposed inconsistent first/last-value parsing.
  One shared parser now rejects duplicate keys in both files; 8 focused tests pass.
  The independent read-only review found the P1 closed after this correction.

- Final archive verification completed: six Release Gate criteria PASS, twelve
  real upload cases PASS, twelve fresh performance series retained. Same-project
  backup/damage/restore and dependency outages pass; original RC2 unchanged.
- Full pytest against disposable PostgreSQL: 344 passed. A previously skipped
  legacy migration test required a subprocess outside the test event loop and
  a current-head assertion. Test process settings are isolated from the lab.
  Failed bootstrap/harness logs remain recorded; installed images unchanged.
