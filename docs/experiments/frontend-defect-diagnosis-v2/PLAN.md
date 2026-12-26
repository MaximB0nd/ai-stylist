# New natural defect: native anchor clamped at the document boundary

Baseline: 2b0a1e8d63fb44310c5644e15690d8eb268be494.
Issue: FRONT-34, #160. Submission: 0104-pz06-simonenko-v2.

Initial exploration ran before changing product code: all six links passed at
1366x768; links 13 and 17 selected 21 at 1920x1080. The source bytes and raw
observations are retained under results/discovery-*.json. Predictions were
written in hypotheses.md before the first CDP localization. initial-trace.json
contains the first actual pause; initial-regression.* records the failing test
before implementing a correction. No defect was seeded.

Contract: an explicit anchor click marks its requested section even when native
scrolling cannot place that section at the CSS offset because the document ends.
Manual wheel/touch/scroll-key actions release that explicit target and use the
normal viewport-based section rule. The final-section link is the normal control.

Repeat links 13, 17 and 21 three times at 1920x1080 with the same test and literal
expected IDs on frozen before and after snapshots. Keep the 1366x768 links and
390x844 regression, direct hash, repeated click, manual wheel/key actions and
navigation away/back. Do not intercept requests, replace DOM/APIs or edit CSS
to produce the failure. Run the entire configured JS and Python frontend suites.

Extend the existing opt-in diagnostics with remainingScroll and targetGap. Check
the unchanged original selection algorithm with the extended diagnostic module
on a separately labelled instrumented snapshot, and compare it with the fixed
product. Check one settled record per transition and agreement with actual DOM.
Preserve all source hashes, versions and recorded results; do not overwrite v1.
