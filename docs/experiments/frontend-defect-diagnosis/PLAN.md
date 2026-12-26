# MDK01.04 PZ06 — historical frontend defect

Student: Sofia Simonenko, C324. Issue: FRONT-34, #160.

This plan precedes the new PZ06 runs. The cause is already known from PZ05;
the experiment is explicitly historical, not a new blind discovery.
Before: 422997977b02c4298c2d4a6bdd88e17bf3f32bea.
Historical fix: e0db688fcfd16c8fcf8a808b3279580780b76e62 (PR #159).

Contract: after a completed native anchor transition, the target section's link
has aria-current=true. CSS scroll-margin-top defines its intended position.
Run the same first, third and final links three times at 1366x768 on both versions.
Check the final link as the normal control and repeat corrected cases at 390x844.
Preserve actual failures, DOM state, source hashes and browser exceptions.

Distinguishing observations (historical alternatives, not fresh unknown hypotheses):
1. Bad link target: inspect hash and existence/identity of the target section.
2. Failed scrolling: inspect target top against computed scroll-margin-top.
3. Wrong selection band: pause in setCurrent; inspect sectionId, callback entries
   and rootBounds, and compare with the correctly positioned target.

Add opt-in product diagnostics. Correlate anchor, changed selection and settled
outcome using an operation ID. Record only IDs, numeric geometry and matched.
Intermediate selections during smooth scrolling are not final failures.
Turn diagnostics off by default and verify zero records in disabled mode.

Reproduce failing diagnostic output in a separate historical snapshot with only
diagnostic imports/hooks added. Removing those additions must restore the
original selection source exactly. Do not intercept requests or replace DOM/APIs.
Run frontend JS tests with coverage and frontend Python tests.
